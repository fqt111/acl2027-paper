"""Recreate the two fixed-query DS7 reads in Figure 1 using a local checkpoint."""
import argparse, json, torch
from pathlib import Path
from transformers import AutoModelForCausalLM
from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--checkpoint', required=True, help='Local DS7 checkpoint directory')
args=parser.parse_args()
x=json.loads((Path(__file__).resolve().parents[2]/'data/figure1-read-example.json').read_bytes())
x['path']=args.checkpoint
torch.set_num_threads(2);torch.set_num_interop_threads(1)
model=AutoModelForCausalLM.from_pretrained(x['path'],dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).eval();base=ALL_ATTENTION_FUNCTIONS['sdpa'];data={}
class Finished(Exception):pass
def grab(module,q,k,v,attention_mask=None,**kw):
 if module.layer_idx!=13:return base(module,q,k,v,attention_mask,**kw)
 assert q.shape[2]==342 and q.shape[1]==28 and k.shape[1]==v.shape[1]==4 and not kw.get('sliding_window')
 g=torch.tensor(x['direction_head0'],dtype=torch.float64);g=g/g.norm()
 val=v[0,0,339].double();norm=val.norm();u=val/norm;tangent=g-(g*u).sum()*u;w=u+tangent
 # Native treatment stores its rotated value in BF16.
 from qualified_native_math import kv_value_tangent
 actual=kv_value_tangent(v[0,0,339].reshape(1,-1),torch.tensor(x['direction_head0'],dtype=torch.float32),num_heads=1,head_size=128).reshape(-1)
 rounded=(norm*w/w.norm()).to(torch.bfloat16)
 after=actual.double();delta=after-val
 data['fp64_then_bf16_matches_native_operator']=bool(torch.equal(actual,rounded))
 readings=[]
 for row in (340,341):
  query=q[0,0,row].double();keys=k[0,0,:row+1].double();vals=v[0,0,:row+1].double()
  weights=(keys@query*kw.get('scaling',module.scaling)).softmax(0)
  before=weights@vals;edited=vals.clone();edited[339]=after;updated=weights@edited
  expect=weights[339]*delta
  assert (updated-before-expect).abs().max()<1e-10
  readings.append(dict(row=row,alpha=float(weights[339]),remaining=float(1-weights[339]),mass_older_than_338=float(weights[:338].sum()),weight_338=float(weights[338]),weight_cue=float(weights[340]),weight_next=float(weights[341]) if row==341 else 0.,shift_norm=float(expect.norm()),dot_identity_max_error=float((updated-before-expect).abs().max())))
 data.update(rows=readings,delta_norm=float(delta.norm()),model_path=x['path']);raise Finished
ALL_ATTENTION_FUNCTIONS.register('sdpa',grab)
try:
 with torch.inference_mode():model.model(input_ids=torch.tensor([x['ids']]),use_cache=False)
except Finished:pass
assert len(data['rows'])==2;print(json.dumps(data))
