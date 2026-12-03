"""Teacher force four matched histories. Intervene causally at the five actual deployment addresses."""
import gzip,hashlib,json,os,sys
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForCausalLM
from transformers.cache_utils import DynamicCache
from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
from qualified_native_math import kv_value_tangent
from vllm.v1.sample.ops.topk_topp_sampler import apply_top_k_top_p_pytorch

def main(plan,destination):
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    assert plan['device']=='cpu' and not torch.cuda.is_available()
    model=AutoModelForCausalLM.from_pretrained(plan['model_path'],dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).eval()
    bank=Path(plan['bank']);assert hashlib.sha256(bank.read_bytes()).hexdigest()==plan['bank_sha']
    with np.load(bank,allow_pickle=False) as f:gs={(c,l):torch.from_numpy(f[f'G_GLOBAL.{c}.{l}'].copy()) for c in plan['mask'] for l in plan['layers']}
    original=ALL_ATTENTION_FUNCTIONS['sdpa'];active={};records=[];checks=[]
    def observe(module,q,k,v,attention_mask=None,**kwargs):
        out,aux=original(module,q,k,v,attention_mask,**kwargs)
        layer=module.layer_idx
        if not active.get('reading') or layer not in plan['layers']:return out,aux
        rows=active['query'];cursor=active['cursor'];offset=[t-cursor for t in rows];kv=k.shape[1];heads=q.shape[1];dim=q.shape[-1]
        assert min(offset)>=0 and max(offset)<q.shape[2] and k.shape[2]==cursor+q.shape[2] and not kwargs.get('sliding_window')
        Q=q[0,:,offset,:].float().reshape(kv,-1,dim);scale=kwargs.get('scaling',module.scaling)
        scores=(torch.bmm(Q,k[0].float().transpose(1,2))*scale).reshape(heads,len(rows),-1)
        weights=scores.masked_fill(torch.arange(k.shape[2])[None,None,:]>torch.tensor(rows)[None,:,None],float('-inf')).softmax(-1)
        address=active['address'];matches=active['matched']
        own=weights[:,:,address];controls=weights[:,:,[t if t is not None else 0 for t in matches]].mean(0)
        active['read'].append(own.mean(0));active['comparison'].append(controls)
        if active['arm']=='D':
            # Compare the actual five stored writes with reverting those five vectors at this head read only.
            displacements=torch.stack(active['displacements'][layer],dim=1).repeat_interleave(heads//kv,dim=0)
            assert displacements.shape==(heads,5,dim)
            direct=torch.bmm(own,displacements)
            active['norm'].append(direct.norm(dim=-1).mean(0))
            if active['verify'] and layer==plan['layers'][0]:
                t=rows[0];key=k[0,0,:t+1].double();query=q[0,0,offset[0]].double()
                a=(key@query*scale).softmax(0);val=v[0,0,:t+1].double();reverted=val.clone()
                reverted[address]-=displacements[0].double()
                residual=float((a@val-a@reverted-a[address]@displacements[0].double()).abs().max())
                repro=float((a[address]@displacements[0].double()-direct[0,0].double()).abs().max())
                assert residual<1e-9 and repro<2e-4
                checks.append([residual,repro])
        return out,aux
    ALL_ATTENTION_FUNCTIONS.register('sdpa',observe);calls=0
    try:
        with torch.inference_mode():
            for idx,item in enumerate(plan['rows']):
                seq=item['ids'];ev=item['events'];assert len(set(ev))==len(ev)==5
                logical=sorted({t for trip in item['triplets'] for t in trip[1:]});measurements={};base_pre=None
                for arm in ('B','C','F','D'):
                    inp=[];mapping=[]
                    for i,token in enumerate(seq):
                        if i in ev:inp.extend(plan['insertions'].get(arm,[]))
                        mapping.append(len(inp));inp.append(token)
                    addrs=[mapping[i-1] for i in ev];cuts=[mapping[i] for i in ev]
                    control=[None if i is None else mapping[i] for i in item['control']]
                    qs=[mapping[t] for t in logical];cache=DynamicCache(config=model.config);cur=0;diff={l:[] for l in plan['layers']}
                    active.clear();active.update(arm=arm,reading=False,query=qs,address=addrs,matched=control,displacements=diff,read=[],comparison=[],norm=[],verify=idx==0)
                    def forward(stop):
                        nonlocal cur,calls
                        assert cur<stop
                        active['cursor']=cur
                        y=model.model(input_ids=torch.tensor([inp[cur:stop]]),past_key_values=cache,use_cache=True,attention_mask=torch.ones((1,stop),dtype=torch.long)).last_hidden_state[0]
                        cur=stop;calls+=1;assert cache.get_seq_length()==cur
                        return y
                    for z,(j,cut) in enumerate(zip(ev,cuts)):
                        while cur<cut:
                            hidden=forward(min(cut,cur+512))
                        if z==0 and arm in ('B','D'):
                            last=hidden[-1].clone()
                            if arm=='B':base_pre=last
                            else:assert torch.equal(base_pre,last)
                        if arm=='D':
                            assert addrs[z]==cut-1
                            for l in plan['layers']:
                                slot=cache.layers[l].values[0,:,cut-1,:];before=slot.float().clone()
                                new=kv_value_tangent(slot.reshape(1,-1),gs[seq[j],l],num_heads=slot.shape[0],head_size=slot.shape[1],rho=1.).reshape_as(slot)
                                slot.copy_(new);diff[l].append(slot.float()-before)
                    assert cur==cuts[-1];active['reading']=True;ys=forward(len(inp))
                    assert len(active['read'])==len(plan['layers'])
                    late_start=mapping[item['start']]-cuts[-1];hidden=ys[late_start:]
                    assert len(hidden)==len(item['classes']) and len(hidden)<=128
                    logits=model.lm_head(hidden).float()/.6;z=apply_top_k_top_p_pytorch(logits,None,torch.full((len(hidden),),.95))
                    mass=(z[:,plan['r12']]-z.logsumexp(1,keepdim=True)).exp().sum(1)
                    assert torch.isfinite(mass).all() and all(min(qs)>addr for addr in addrs)
                    measurements[arm]=dict(mass=mass.tolist(),read=torch.stack(active['read']).mean(0).tolist(),comparison=torch.stack(active['comparison']).mean(0).tolist(),
                        direct_norm=torch.stack(active['norm']).mean(0).tolist() if arm=='D' else None)
                record=dict(key=item['key'],events=ev,control=item['control'],triplets=item['triplets'],logical=logical,start=item['start'],classes=item['classes'],arms=measurements)
                with Path('trace_'+str(idx)+'.json.gz').open('xb') as f:f.write(gzip.compress(json.dumps(record,separators=(',',':')).encode()))
                records.append(record)
    finally:ALL_ATTENTION_FUNCTIONS.register('sdpa',original)
    data=dict(traces=len(records),conditions=4*len(records),forward_chunks=calls,gen=0,grade=0,checks=checks,records=records)
    tmp=destination.with_suffix('.part')
    with tmp.open('xb') as f:f.write(gzip.compress(json.dumps(data,separators=(',',':')).encode()));f.flush();os.fsync(f.fileno())
    os.link(tmp,destination);tmp.unlink()
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_bytes()),Path(sys.argv[2]))
