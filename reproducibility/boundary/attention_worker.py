"""Fixed continuation after one D4-eligible cue. Capture normalized reads at matched queries."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForCausalLM
from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
from qualified_native_math import kv_value_tangent

def run(p):
    torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.backends.cuda.matmul.allow_tf32=False
    dev=p['device'];model=AutoModelForCausalLM.from_pretrained(p['model_path'],dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).eval().to(dev)
    if dev=='cuda':
        assert str(torch.cuda.get_device_properties(0).uuid).lower().replace('gpu-','')==os.environ['SLOT_UUID'].lower().replace('gpu-','')
    else: assert not torch.cuda.is_available()
    bank=Path(p['bank']);assert hashlib.sha256(bank.read_bytes()).hexdigest()==p['bank_sha']
    with np.load(bank,allow_pickle=False) as z:
        directions={(c,l):torch.from_numpy(z[f'G_GLOBAL.{c}.{l}'].copy()).to(dev) for c in p['mask'] for l in p['layers']}
    saved=ALL_ATTENTION_FUNCTIONS['sdpa'];event={};records=[];checks=[]
    def attention(module,q,k,v,attention_mask=None,**kw):
        out,aux=saved(module,q,k,v,attention_mask,**kw)
        l=module.layer_idx
        if l not in p['layers']:return out,aux
        pos=event['pos'];addr=event['addr'];qs=event['qs'];nkv=v.shape[1];hd=v.shape[-1]
        assert q.shape[2]==k.shape[2]==v.shape[2] and q.shape[0]==1 and not kw.get('sliding_window') and not kw.get('dropout',0)
        if event['arm']=='D':
            assert addr==pos-1
            old=v[0,:,addr];upd=kv_value_tangent(old.reshape(1,-1),directions[event['cue'],l],num_heads=nkv,head_size=hd,rho=1.).reshape_as(old)
            alt=v.clone();alt[0,:,addr,:]=upd
            after,_=saved(module,q,k,alt,attention_mask,**kw)
            out=torch.cat((out[:,:pos],after[:,pos:]),dim=1)
        # HF already applied RoPE, normalization, and GQA head indexing at this hook.
        # Compute just the selected causal query rows, never a full attention matrix.
        heads=q.shape[1];repeat=heads//nkv
        Q=q[0,:,qs,:].reshape(nkv,repeat*len(qs),hd).float()
        scores=torch.bmm(Q,k[0].float().transpose(1,2)).reshape(heads,len(qs),-1)*kw.get('scaling',module.scaling)
        mask=torch.arange(k.shape[2],device=dev)[None,:]>torch.as_tensor(qs,device=dev)[:,None]
        weights=scores.masked_fill(mask[None],float('-inf')).softmax(-1)
        assert weights.shape[0]==heads
        event['layers'].append(torch.stack([weights[:,:,addr].mean(0),weights[:,:,pos-1].mean(0)],dim=-1))
        if event['verify'] and l==p['layers'][0]:
            # Independent float64 dot/softmax for one head, plus a direct read before rounding.
            t=qs[0];key=k[0,0,:t+1].double();alpha=(key@q[0,0,t].double()*kw.get('scaling',module.scaling)).softmax(0)
            err=float(abs(alpha[addr]-weights[0,0,addr]));assert err<2e-5
            val=v[0,0,:t+1].double();disp=torch.ones_like(val[addr])*.125
            copy=val.clone();copy[addr]+=disp
            residual=float((alpha@copy-alpha@val-alpha[addr]*disp).abs().max());assert residual<1e-10
            checks.append([event['arm'],err,residual])
        return out,aux
    ALL_ATTENTION_FUNCTIONS.register('sdpa',attention)
    from vllm.v1.sample.ops.topk_topp_sampler import apply_top_k_top_p_pytorch as apply_top_k_top_p
    try:
        with torch.inference_mode():
            for idx,row in enumerate(p['rows']):
                tokens=row['ids'];j=row['cue_pos'];cue=tokens[j];assert cue in p['mask']
                result={};base_pre=None
                logical=sorted(set([j]+[q for entry in row['triplets'] for q in entry[1:]]))
                for arm in ('B','C','F','D'):
                    ins=p['insertions'].get(arm,[]);inp=tokens[:j]+ins+tokens[j:];pos=j+len(ins);qs=[q+len(ins) for q in logical]
                    event.update(pos=pos,addr=j-1,arm=arm,cue=cue,qs=qs,layers=[],verify=idx==0)
                    H=model.model(input_ids=torch.tensor([inp],device=dev),use_cache=False).last_hidden_state
                    hidden=H[0,qs];z=model.lm_head(hidden).float()/.6
                    filtered=apply_top_k_top_p(z,None,torch.full((len(qs),),.95,device=dev))
                    mass=(filtered[:,p['r12']]-filtered.logsumexp(1,keepdim=True)).exp().sum(1)
                    assert torch.isfinite(mass).all() and len(event['layers'])==len(p['layers'])
                    logits_pre=model.lm_head(H[0,j-1]).float()
                    if arm=='B':base_pre=logits_pre.clone()
                    if arm=='D':assert torch.equal(base_pre,logits_pre)
                    measures=torch.stack(event['layers']).cpu().numpy()
                    result[arm]=dict(mass=mass.cpu().tolist(),read=measures.tolist())
                record=dict(key=row['key'],logical=logical,triplets=row['triplets'],cue=cue,j=j,arms=result)
                import gzip
                with Path('trace_'+str(idx)+'.json.gz').open('xb') as fp:fp.write(gzip.compress(json.dumps(record,separators=(',',':')).encode()))
                records.append(record)
        return dict(rows=records,checks=checks,device=dev,loads=1,forwards=len(records)*4,gen=0)
    finally:ALL_ATTENTION_FUNCTIONS.register('sdpa',saved)
if __name__=='__main__':
    import gzip
    plan=json.loads(Path(sys.argv[1]).read_text());result=run(plan)
    dst=Path(sys.argv[2]);tmp=dst.with_suffix('.part')
    with tmp.open('xb') as f:f.write(gzip.compress(json.dumps(result,separators=(',',':')).encode()));f.flush();os.fsync(f.fileno())
    os.link(tmp,dst);tmp.unlink()
