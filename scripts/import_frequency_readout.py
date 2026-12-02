"""Verify the two new interventions against the prior paired B/D4 records."""
import gzip
import hashlib
import json
import sys
from pathlib import Path
PAPER=Path(__file__).resolve().parents[1]
DATA=PAPER/'data'
CELLS=('ds7.math500','ds7.aime24','q8.math500','q8.aime24')
ARMS={'D':'Preceding V, every cue','F':'Preceding V, first cue','H':'Layer output, every cue','C':'Current V, every cue','R':'Preceding V, random'}
def read(path):return json.loads(path.read_bytes())
def digest(raw):return hashlib.sha256(raw).hexdigest()
def ingest(folder):
    final=read(folder/'FINAL.json');p=read(folder/'PROTOCOL.json')
    assert final['protocol_sha']==digest((folder/'PROTOCOL.json').read_bytes()) and set(final['cells'])==set(CELLS)
    assert (final['new'],final['reused'],final['logical'])==(16960,16960,33920)
    parent=read(DATA/'d4-formal-mechanism.json');assert parent['source_sha256']==p['parent_sha'] and parent['seeds']==p['seeds']
    buf=(DATA/'d4-formal-mechanism-pairs.json.gz').read_bytes();assert digest(buf)==parent['records_sha256']
    old={(m+'.'+t,q,s):(h,prompt,ar) for m,t,q,s,h,prompt,ar in json.loads(gzip.decompress(buf))}
    assert len(old)==8480
    ev=json.loads(gzip.decompress((folder/'D4_EVENT_COUNTS.json.gz').read_bytes()))
    out={};allrows=[];refs={}
    for cell in CELLS:
        z=final['cells'][cell];buf=(folder/'PAIRS'/(cell+'.json.gz')).read_bytes()
        assert z['pairs_sha']==digest(buf) and z['parent_pairs']==parent['cells'][cell]['pairs_sha']
        rows=json.loads(gzip.decompress(buf));n=4000 if cell.endswith('math500') else 240;assert len(rows)==n
        events={(q,s):v for q,s,v in ev[cell]};seen=set();tot={a:[0,0,0,0] for a in 'BDFH'}
        for item in rows:
            q,s=item['key'],item['seed'];k=q,s;assert k not in seen;seen.add(k)
            host,prompt,prev=old[cell,q,s];ar=item['arms'];assert set(ar)==set('BDFH') and ar['F']['uuid']==ar['H']['uuid']
            for a,r in ar.items():
                assert (r['key'],r['seed'],r['host'],r['prompt'])==(q,s,host,prompt)
                if a in 'BD':assert [r[f] for f in ('correct','n','cap','uuid','result','native')]==prev[a]
                else:assert len(r['score'])==64 and r['edits']==(min(1,r['cues']) if a=='F' else r['cues'])
                for j,value in enumerate([r['correct'],r['n'],r['cap'],r['edits'] if a in 'FH' else events[k] if a=='D' else 0]):tot[a][j]+=value
            allrows.append([cell,q,s,host,prompt,events[k],{a:[ar[a][f] for f in ('correct','n','cap','uuid','edits','cues','result','native','score')] for a in 'FH'}])
        assert seen==set(events)=={(q,s) for c,q,s in old if c==cell}
        for a,(c,t,cap,e) in tot.items():
            v=z['arms'][a];assert (v['n'],v['correct'],v['total_tokens'],v['caps'])==(n,c,t,cap)
            assert abs(v['delta_pp']-100*(c-tot['B'][0])/n)<1e-9 and abs(v['compression']-100*(1-t/tot['B'][1]))<1e-9
            v['interventions']=e
        for rel,source in z['sources'].items():
            f=Path(rel);assert not f.is_absolute() and '..' not in f.parts
            if rel not in refs:refs[rel]=digest(gzip.decompress((folder/rel).read_bytes()))
            assert refs[rel]==source
        for a in 'CR':z['arms'][a]=parent['cells'][cell]['arms'][a]
        out[cell]={k:v for k,v in z.items() if k!='sources'}
    buf=gzip.compress(json.dumps(allrows,separators=(',',':'),sort_keys=True).encode(),mtime=0)
    (DATA/'frequency-readout-pairs.json.gz').write_bytes(buf)
    data=dict(cells=out,parent=p['parent_sha'],final_sha=digest((folder/'FINAL.json').read_bytes()),protocol_sha=final['protocol_sha'],seeds=p['seeds'],pair_sha=digest(buf),new=16960,
              fields=['cell','question_key','seed','host','prompt_sha','recurrent_D4_events','new_arms'],arm_fields=['correct','tokens','cap','GPU_UUID','events','eligible','result_sha','native_sha','score_sha'])
    (DATA/'frequency-readout.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
def pct(x,signed=False):return format(x,'+.2f' if signed else '.2f').replace('-',r'\textminus{}')
def render():
    cells=read(DATA/'frequency-readout.json')['cells']
    lines=[r'\begin{table*}[t]\centering\small\setlength{\tabcolsep}{4pt}',r'\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}ll*{6}{r}@{}}\toprule',
       r'&&\multicolumn{2}{c}{DeepSeek 7B}&\multicolumn{2}{c}{Qwen3-8B}&\multicolumn{2}{c}{Model mean}\\',r'\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(l){7-8}',
       r'Task & Intervention & '+' & '.join([r'$\Delta A$ & $C$']*3)+r'\\\midrule']
    for i,(task,tname) in enumerate([('math500','MATH500'),('aime24','AIME24')]):
        if i:lines.append(r'\midrule')
        for j,(a,label) in enumerate(ARMS.items()):
            v=[cells[m+'.'+task]['arms'][a] for m in ('ds7','q8')]
            row=[tname if j==0 else '',label]
            for x in v:row.extend([pct(x['delta_pp'],True),pct(x['compression'])])
            row.extend([pct(sum(x['delta_pp'] for x in v)/2,True),pct(sum(x['compression'] for x in v)/2)])
            lines.append(' & '.join(row)+r'\\')
    lines.extend([r'\bottomrule\end{tabular*}',r'\caption{Full-task ablations with eight draws per question. Changes in accuracy $\Delta A$ (points) and tokens $C$ (percent saved) use the baseline paired in this ablation. Each task mean weights its two models equally. First cue allows zero or one write event per answer. At its own cues, the layer-output control matches the direct D4 contribution for the same local state.}\label{tab:formal-mechanism}\end{table*}'])
    (PAPER/'tables/cue-frequency-readout.tex').write_text('\n'.join(lines)+'\n')
    detail=[r'\begin{table*}[t]\centering\small\setlength{\tabcolsep}{3.5pt}',r'\begin{tabular}{lllrrrrrr}\toprule',r'Model & Task & Condition & Correct / draws & Mean tokens & Events / draw & Cap & Gain & Loss\\\midrule']
    for i,k in enumerate(CELLS):
        if i:detail.append(r'\midrule')
        m,t=k.split('.')
        for j,a in enumerate('DFH'):
            v=cells[k]['arms'][a];row=[('DS7' if m=='ds7' else 'Qwen3-8B') if j==0 else '',('AIME24' if t=='aime24' else 'MATH500') if j==0 else '',ARMS[a],f"{v['correct']:,}/{v['n']:,}",f"{v['mean']:,.1f}",f"{v['interventions']/v['n']:.2f}",str(v['caps']),str(v['gains']),str(v['losses'])]
            detail.append(' & '.join(row)+r'\\')
    detail.extend([r'\bottomrule\end{tabular}',r'\caption{Write frequency and direct layer-output controls. Events count logical cue positions and exclude physical reconstruction. Gain and loss count correctness flips relative to the paired baseline.}\label{tab:frequency-outcomes}\end{table*}'])
    (PAPER/'tables/cue-frequency-outcomes.tex').write_text('\n'.join(detail)+'\n')
    def events(a):return [cells[k]['arms'][a]['interventions']/cells[k]['arms'][a]['n'] for k in CELLS]
    d=events('D');f=events('F')
    def compression_span(arm):
        vals=[cells[k]['arms'][arm]['compression'] for k in CELLS]
        return f"{min(vals):.2f}--{max(vals):.2f}"+r'\%'
    more=[cells[k]['arms']['D']['compression']-cells[k]['arms']['H']['compression'] for k in CELLS]
    lower=sum(cells[k]['arms']['D']['correct']<cells[k]['arms']['H']['correct'] for k in CELLS)
    scope = 'all four settings' if lower == len(CELLS) else f'{lower} of the four settings'
    text=(f"The first-cue policy averages {min(f):.2f}--{max(f):.2f} edited positions per answer and saves {compression_span('F')} of tokens. "
          f"D4 edits {min(d):.1f}--{max(d):.1f} positions per answer and saves {compression_span('D')}. "
          f"Applying the matched change to the layer output at every cue saves {compression_span('H')}. "
          f"Storing the change in the predecessor yields {min(more):.2f}--{max(more):.2f} additional percentage points of compression. The layer-output control retains more correct answers in {scope} "
          +r"(Table~\ref{tab:frequency-outcomes}).")
    (PAPER/'sections/cue-frequency-results.tex').write_text(text+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:ingest(Path(sys.argv[1]).resolve())
    render()
