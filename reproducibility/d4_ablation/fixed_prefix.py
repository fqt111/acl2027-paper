"""HF fixed-prefix diagnostic of a single event vs. a cue-local residual on the same trace."""
import hashlib,json,sys,time
from pathlib import Path
import torch
import torch.nn.functional as F
import numpy as np
from transformers import AutoModelForCausalLM
from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
from qualified_native_math import kv_value_tangent
def read(f):return json.loads(f.read_bytes())
def write(f,v):
    with f.open('x') as o:json.dump(v,o)
def compare(a,b):
    a=a.float();b=b.float()
    aa=a-a.mean(dim=-1,keepdim=True);bb=b-b.mean(dim=-1,keepdim=True)
    return dict(rel_l2=((aa-bb).norm(dim=-1)/aa.norm(dim=-1).clamp_min(1e-8)).tolist(),
                tv=(.5*(a.softmax(-1)-b.softmax(-1)).abs().sum(-1)).tolist(),top1=(a.argmax(-1)==b.argmax(-1)).tolist())
def main():
    lane=Path(sys.argv[1]);p=read(lane/'PLAN.json');model=AutoModelForCausalLM.from_pretrained(p['model_path'],dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).eval().cuda()
    torch.set_num_threads(2);torch.backends.cuda.matmul.allow_tf32=False
    archive=Path(p['bank']);assert hashlib.sha256(archive.read_bytes()).hexdigest()==p['bank_sha']
    with np.load(archive) as weights:g={(c,l):torch.from_numpy(weights[f'G_GLOBAL.{c}.{l}'].copy()).cuda() for c in p['mask'] for l in p['layers']}
    native=ALL_ATTENTION_FUNCTIONS['sdpa'];mode=['B'];event={};project={}
    def attend(module,q,k,v,attention_mask=None,**kw):
        out,aux=native(module,q,k,v,attention_mask,**kw);l=module.layer_idx
        if mode[0]=='B' or l not in p['layers']:return out,aux
        pos=event['position'];cue=event['cue'];kv=v.shape[1];head=v.shape[-1];per=q.shape[1]//kv
        assert q.shape[2]==v.shape[2] and v.shape[0]==1 and not kw.get('sliding_window') and not kw.get('dropout',0)
        old=v[0,:,pos-1,:];new=kv_value_tangent(old.reshape(1,-1),g[cue,l],num_heads=kv,head_size=head).reshape_as(old)
        if mode[0]=='D':
            lifted=v.clone();lifted[0,:,pos-1,:]=new
            alt,_=native(module,q,k,lifted,attention_mask,**kw)
            z=out.clone();z[:,pos:]=alt[:,pos:];return z,aux
        query=q[0,:,pos,:].float().reshape(kv,per,head)
        key=k[0,:,:pos+1].float()
        a=(torch.bmm(query,key.transpose(1,2))*kw.get('scaling',module.scaling)).softmax(-1)[:,:,pos-1]
        project[l]=(a[...,None]*(new.float()-old.float())[:,None,:]).reshape(1,-1).to(out.dtype)
        return out,aux
    ALL_ATTENTION_FUNCTIONS.register('sdpa',attend)
    for l in p['layers']:
        def add(module,args,out,layer=l):
            if mode[0]=='H':
                z=F.linear(project.pop(layer),module.weight)
                out=out.clone();pos=event['position'];out[:,pos]=(out[:,pos].float()+z.float()).to(out.dtype)
            return out
        model.model.layers[l].self_attn.o_proj.register_forward_hook(add)
    result=[]
    with torch.inference_mode():
        for sample in p['rows']:
            ids=sample['ids'];pos=sample['position'];cue=ids[pos];assert cue in p['mask'] and len(ids)==pos+9
            event.update(position=pos,cue=cue);logits={}
            for name in ('B','D','H'):
                mode[0]=name;assert not project
                y=model.model(input_ids=torch.tensor([ids],device='cuda'),use_cache=False).last_hidden_state[:,pos-1:,:]
                logits[name]=model.lm_head(y)[0].float();assert not project
            assert torch.equal(logits['B'][0],logits['D'][0]) and torch.equal(logits['B'][0],logits['H'][0])
            result.append(dict(ordinal=sample['ordinal'],position=pos,cue=cue,pre_identical=True,
                comparisons={a+b:compare(logits[a][1:],logits[b][1:]) for a,b in [('B','D'),('B','H'),('D','H')]}))
    write(lane/'RESULT.json',dict(model=p['model'],rows=result,uuid=str(torch.cuda.get_device_properties(0).uuid),natural_generations=0,forward_calls=3*len(result)))
if __name__=='__main__':main()
