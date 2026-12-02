"""D4 controls. An arm shares the draw, cue, layers and frozen bank on its GPU."""
import hashlib
import torch
from qualified_native_math import kv_value_tangent, qkv_output_tensor, qkv_local_layout
from paged_value import value_row


def random_bank(model, cue, layer, learned):
    seed = int.from_bytes(hashlib.sha256(f'angle-control-v1/{model}/{cue}/{layer}'.encode()).digest()[:8], 'big')
    rng = torch.Generator(device='cpu').manual_seed(seed)
    return torch.randn(learned.shape, dtype=torch.float32, generator=rng).to(learned.device)


def rotate_random(x, learned, random, dtype):
    x = x.to(dtype)
    vnorm = x.norm(dim=-1, keepdim=True)
    u = x / vnorm.clamp_min(1e-8)
    def tangent(g):
        g = g.reshape_as(x).to(dtype)
        g = g / g.norm(dim=-1, keepdim=True).clamp_min(1e-8)
        return g - (g*u).sum(dim=-1, keepdim=True)*u
    amplitude = tangent(learned).norm(dim=-1, keepdim=True)
    r = tangent(random)
    rnorm = r.norm(dim=-1, keepdim=True)
    w = u + r * (amplitude / rnorm.clamp_min(1e-8))
    active = (vnorm > 1e-8) & (amplitude > 8*torch.finfo(torch.float32).eps) & (rnorm > 1e-8)
    return torch.where(active, vnorm*w/w.norm(dim=-1,keepdim=True).clamp_min(1e-8), x)


def diagnostic(before, after, direction, random):
    x=before.double().reshape(-1,128)
    r=x.norm(dim=1,keepdim=True)
    unit=x/r.clamp_min(1e-8)
    g=direction.double().reshape_as(x)
    g=g/g.norm(dim=1,keepdim=True).clamp_min(1e-8)
    tang=g-(unit*g).sum(dim=1,keepdim=True)*unit
    w=unit+tang
    ref=r*w/w.norm(dim=1,keepdim=True).clamp_min(1e-8)
    actual=after.double().reshape_as(x)
    if random is not None:
        # Independent scalar geometry: project a random ray then rotate by atan(||learned tangent||).
        ray=random.double().reshape_as(x)
        ray=ray-(ray*unit).sum(1,keepdim=True)*unit
        angle=tang.norm(dim=1,keepdim=True).atan()
        ref=r*(unit*angle.cos()+ray/ray.norm(dim=1,keepdim=True).clamp_min(1e-8)*angle.sin())
    return float((actual-ref).norm()/r.norm().clamp_min(1e-8))


def install(owner, layer, attn, arm):
    if arm=='C':
        def current(module,args,output):
            tensor=qkv_output_tensor(output)
            start,width,_,head_size=qkv_local_layout(module)
            assert width==owner.heads*head_size and head_size==128
            for state,slot,pos,cue,step,replay,end in owner.g_events:
                row=tensor[end,start:start+width]
                before=row.clone()
                witness=state['probe'] and layer==owner.layers[0] and not state.get('g_proof')
                if witness: qk=tensor[end,:start].clone()
                direction=owner.direction[cue,layer]
                after=kv_value_tangent(before.view(1,-1),direction,num_heads=owner.heads,head_size=128)[0]
                row.copy_(after)
                if witness:
                    assert torch.equal(qk,tensor[end,:start]) and torch.equal(row,after)
                    state['g_proof']=[layer,cue,diagnostic(before,row,direction,None),'projected_value',pos,pos]
            return output
        attn.qkv_proj.register_forward_hook(current)
    else:
        def preceding(module,args):
            from paged_value import apply
            for state,slot,pos,cue,step,replay,end in owner.g_events:
                cache=owner.r.kv_caches[layer]
                g=owner.direction[cue,layer]
                witness=state['probe'] and layer==owner.layers[0] and not state.get('g_proof')
                rand=None
                if arm=='D':
                    before,after,_=apply(cache,owner.table,slot,pos-1,owner.bs,owner.heads,g)
                else:
                    row,(blk,offset)=value_row(cache,owner.table,slot,pos-1,owner.bs,owner.heads)
                    before=row.clone()
                    if witness: original=cache[blk].clone()
                    rand=owner.random_directions[cue,layer]
                    after=rotate_random(before,g,rand,torch.float32).to(row.dtype)
                    row.copy_(after)
                    if witness:
                        original[:,offset,128:]=after
                        assert torch.equal(original,cache[blk])
                if witness:
                    state['g_proof']=[layer,cue,diagnostic(before,after,g,rand),'cached_value',pos-1,pos]
        attn.qkv_proj.register_forward_pre_hook(preceding)
