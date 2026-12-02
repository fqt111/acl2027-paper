"""Cue-local direct addition to the attention branch of the layer residual, TP1."""
import torch
import torch.nn.functional as F
from paged_value import value_row
from qualified_native_math import kv_value_tangent


def pages(cache, blocks, n, component):
    x = cache[..., component].index_select(0, blocks)
    return x.permute(1, 0, 2, 3).reshape(x.shape[1], -1, x.shape[-1])[:, :n, :]


def predecessor_weight(query, cache, table, slot, pos, bs, physical, offset, scale):
    """Exact causal denominator in FP32, computed in tiles to bound temporary memory."""
    keyslice = slice(0,128)
    kvheads = cache.shape[1]
    q = query.float().reshape(kvheads,-1,128)
    target = (q * cache[physical,:,offset,keyslice].float()[:,None,:]).sum(-1) * scale
    total = None
    width = max(1, 1024//bs)
    block_count = (pos+bs)//bs
    for begin in range(0,block_count,width):
        stop = min(block_count,begin+width)
        ids = table[slot,begin:stop].long()
        n = min(pos+1-begin*bs,(stop-begin)*bs)
        keys = pages(cache,ids,n,keyslice).float()
        scores = torch.bmm(q,keys.transpose(1,2))*scale
        part = scores.logsumexp(-1)
        total = part if total is None else torch.logaddexp(total,part)
    return (target-total).exp()


def reference(query, cache, blocks, n, scale, delta, native_head):
    """Separate FP64 read of the same physical prefix, before and after a hypothetical V edit."""
    keys = pages(cache,blocks,n,slice(0,128)).double()
    vals = pages(cache,blocks,n,slice(128,256)).double()
    q = query.double().reshape(keys.shape[0],-1,128)
    weights = (torch.bmm(q,keys.transpose(1,2))*scale).softmax(-1)
    base = torch.bmm(weights,vals)
    vals[:,-2,:] += delta.double()
    changed = torch.bmm(weights,vals)
    err = (base-native_head.double().reshape_as(base)).norm()/base.norm().clamp_min(1e-12)
    return weights[:,:,-2],changed-base,float(err)


def install_readout(owner, layer, attn):
    assert owner.o.p['tp']==1
    impl = attn.attn.impl
    assert impl.alibi_slopes is None and not impl.logits_soft_cap and getattr(impl,'sinks',None) is None
    assert impl.sliding_window in ((-1,-1),(-1,0))
    assert attn.o_proj.bias is None and attn.o_proj.weight.dtype==torch.bfloat16
    assert impl.head_size == 128 and impl.num_kv_heads == owner.heads
    live = []

    def capture(module,args):
        if owner.g_events:
            assert not live
            live.extend(args[:2])  # Actual query and key after the checkpoint's normalization and RoPE.

    def inject(module,args,output):
        if not owner.g_events:
            return
        q,k = live
        live.clear()
        cache = owner.r.kv_caches[layer]
        changes, ends, witnesses = [], [], []
        for state,slot,pos,cue,step,replay,end in owner.g_events:
            row,(blk,off) = value_row(cache,owner.table,slot,pos-1,owner.bs,owner.heads)
            direction = owner.direction[cue,layer]
            candidate = kv_value_tangent(row.reshape(1,-1),direction,num_heads=owner.heads,head_size=128).reshape_as(row)
            delta = candidate.float()-row.float()
            query = q[end].reshape(impl.num_heads,128)
            alpha = predecessor_weight(query,cache,owner.table,slot,pos,owner.bs,blk,off,impl.scale)
            shift = alpha[...,None] * delta[:,None,:]
            changes.append(shift.reshape(-1))
            ends.append(end)
            if state['probe'] and layer==owner.layers[0] and not replay and not state.get('g_proof'):
                start_block, cur_off = divmod(pos,owner.bs)
                cur_blk = owner.table[slot,start_block].long()
                assert torch.equal(cache[cur_blk,:,cur_off,:128], k[end].reshape(owner.heads,128))
                blocks = owner.table[slot,:start_block+1].long()
                untouched = cache[blk,:,off,:].clone()
                ref_alpha, ref_shift, head_err = reference(query,cache,blocks,pos+1,impl.scale,delta,args[0][end])
                alpha_err=float((ref_alpha-alpha.double()).abs().max())
                shift_err=float((ref_shift-shift.double()).norm()/ref_shift.norm().clamp_min(1e-12))
                assert torch.equal(untouched,cache[blk,:,off,:])
                assert alpha_err<1e-4 and shift_err<5e-4 and head_err<.02,(alpha_err,shift_err,head_err)
                witnesses.append((len(changes)-1,state,cue,pos,ref_shift,alpha_err,head_err,shift_err))

        # Project only the delta and add it directly to this token's attention-sublayer
        # residual contribution. No K or V entry receives a write from this hook.
        h = output[0] if isinstance(output,tuple) else output
        weight = module.weight
        projected = F.linear(torch.stack(changes).to(weight.dtype),weight)
        indices=torch.tensor(ends,device=h.device,dtype=torch.long)
        base=h.index_select(0,indices)
        adjusted=(base.float()+projected.float()).to(h.dtype)
        h.index_copy_(0,indices,adjusted)
        for idx,state,cue,pos,ref,alpha_err,head_err,shift_err in witnesses:
            # FP32 projection of the independently recomputed FP64 read difference.
            ref_proj = F.linear(ref.float().reshape(1,-1),weight.float())[0]
            proj_err=float((projected[idx].float()-ref_proj).norm()/ref_proj.norm().clamp_min(1e-12))
            assert proj_err<.015 and torch.equal(h[ends[idx]],adjusted[idx]),proj_err
            state['g_proof']=[layer,cue,shift_err,'cue_residual',pos,pos,alpha_err,head_err,proj_err]
        return output

    attn.attn.register_forward_pre_hook(capture)
    attn.o_proj.register_forward_hook(inject)
