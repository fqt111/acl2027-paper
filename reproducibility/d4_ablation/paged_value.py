"""New finite cache-address API. No sampler recipe or G formula changes."""
def need(x,m):
 if not x:raise ValueError(m)
def integer(x,m):need(type(x)is int and x>=0,m)
def address(table,slot,position,block_size,physical_blocks):
 for x in [slot,position,block_size,physical_blocks]:integer(x,'literal cache indices; bool rejected')
 need(block_size>0 and physical_blocks>0,'nonempty cache');need(table.ndim==2 and slot<table.shape[0],'actual requestslot')
 logical,offset=divmod(position,block_size);need(logical<table.shape[1],'logical block bound');physical=int(table[slot,logical].item());need(0<=physical<physical_blocks,'actual physical block bound');return physical,offset

def value_row(cache,table,slot,position,block_size,kv_heads):
 import torch
 need(cache.dtype==torch.bfloat16 and cache.ndim==4 and cache.shape[1:]==(kv_heads,block_size,256),'source-bound FlashAttention B,H,N,2D BF16 layout')
 need(table.dtype in [torch.int32,torch.int64] and table.device==cache.device,'native block table dtype/device')
 b,o=address(table,slot,position,block_size,cache.shape[0]);return cache[b,:,o,128:],(b,o)

def apply(cache,table,slot,position,block_size,kv_heads,direction):
 import torch
 from qualified_native_math import kv_value_tangent
 row,(b,o)=value_row(cache,table,slot,position,block_size,kv_heads);before=row.detach().clone();block_before=cache[b].detach().clone();out=kv_value_tangent(before.reshape(1,-1),direction,num_heads=kv_heads,head_size=128,rho=1.).reshape(kv_heads,128);row.copy_(out)
 block_after=cache[b].detach().clone();block_after[:,o,128:]=block_before[:,o,128:];need(torch.equal(block_before.view(torch.int16),block_after.view(torch.int16)),'cached K and nonrecipient V preserved');need(torch.equal(row.view(torch.int16),out.view(torch.int16)),'actual cache V writeback');return before,out,(b,o)

def commit_emissions(entries,slot_to_rid,slots,positions,counts,rejected,ids):
 """Arrays are copied from authoritative post-__call__ SamplerOutput, never sample tuple."""
 need(len(slots)==len(positions)==len(counts)==len(rejected)==len(ids),'one native non-spec row/request')
 need(len(set(slots))==len(slots),'no duplicate native slots')
 for slot,pos,nr,nreject,tokens in zip(slots,positions,counts,rejected,ids):
  for x in [slot,pos,nr,nreject]:integer(x,'literal native emission metadata')
  need(nr in [0,1] and nreject==0 and len(tokens)==1,'original non-spec num_sampled/IDs ABI');rid=slot_to_rid.get(slot)
  if rid not in entries:continue
  e=entries[rid];need(e['RID']==rid,'actual RID at slot');need(e.get('_emitted_pending')is None,'one pending emission consumed before next call')
  if nr:
   token=tokens[0];integer(token,'emitted native token');e['_emitted_pending']={'RID':rid,'UID':e['UID'],'seed':e['seed'],'position':pos+1,'token':token}

def consume(e,position,token):
 integer(position,'actual input position');integer(token,'actual input token');x=e.get('_emitted_pending');need(isinstance(x,dict),'authoritative emitted predecessor required');need((x['RID'],x['UID'],x['seed'],x['position'],x['token'])==(e['RID'],e['UID'],e['seed'],position,token),'actual emission -> accepted nextinput identity');e['_emitted_pending']=None;return x
