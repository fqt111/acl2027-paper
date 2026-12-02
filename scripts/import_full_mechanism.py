"""Import verified full-task paired data and render the four formal ablation rows."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
SETTINGS = [('ds7', 'DS7', 'math500', 'MATH500', 500), ('ds7', 'DS7', 'aime24', 'AIME24', 30),
            ('q8', 'Qwen3-8B', 'math500', 'MATH500', 500), ('q8', 'Qwen3-8B', 'aime24', 'AIME24', 30)]
ARMS = ('B', 'D', 'C', 'R')

def load(path):
    return json.loads(path.read_bytes())

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def ingest(folder):
    final = load(folder/'FINAL.json')
    contract = load(folder/'PROTOCOL.json')
    assert final['protocol_sha'] == digest((folder/'PROTOCOL.json').read_bytes())
    assert (final['logical'], final['new'], final['reused']) == (33920, 22624, 11296)
    seeds = set(contract['seeds'])
    assert len(seeds) == 8 and len(final['cells']) == 4
    all_rows = []
    observations = {'new':0, 'original_benchmark':0}
    store = {}
    for model, _, task, _, nq in SETTINGS:
        cell = model+'.'+task
        data = final['cells'][cell]
        packed = (folder/'PAIRS'/(cell+'.json.gz')).read_bytes()
        assert digest(packed) == data['pairs_sha'] and data['samples'] == nq*8
        pairs = json.loads(gzip.decompress(packed))
        membership = {(row['key'],row['seed']) for row in pairs}
        assert len(membership) == len(pairs) == nq*8 and len({key for key,seed in membership}) == nq
        assert {seed for key,seed in membership} == seeds
        totals = {arm:[0,0,0] for arm in ARMS}
        for row in pairs:
            arms = row['arms']
            assert set(arms) == set(ARMS)
            assert all((r['host'],r['key'],r['seed'],r['prompt']) == (row['host'],row['key'],row['seed'],arms['B']['prompt']) for r in arms.values())
            assert arms['C']['uuid'] == arms['R']['uuid']
            if row['host'] == '85':
                assert len({r['uuid'] for r in arms.values()}) == 1
            emitted = {}
            for arm,r in arms.items():
                assert r['origin'] == ('original_benchmark' if row['host']=='139' and arm in ('B','D') else 'new')
                observations[r['origin']] += 1
                assert r['correct'] in (0,1) and 0<r['n']<=32768 and len(r['result'])==len(r['native'])==64
                for j,k in enumerate(('correct','n','cap')):
                    totals[arm][j] += r[k]
                emitted[arm] = [r['correct'],r['n'],r['cap'],r['uuid'],r['result'],r['native']]
            all_rows.append([model,task,row['key'],row['seed'],row['host'],arms['B']['prompt'],emitted])
        for arm,(c,t,cap) in totals.items():
            v = data['arms'][arm]
            assert (v['n'],v['correct'],v['total_tokens'],v['caps']) == (nq*8,c,t,cap)
            assert abs(v['compression']-100*(1-t/totals['B'][1]))<1e-9 and abs(v['delta_pp']-100*(c-totals['B'][0])/(8*nq))<1e-9
        for path,h in data['source_sha'].items():
            rel=Path(path)
            assert not rel.is_absolute() and '..' not in rel.parts and digest(gzip.decompress((folder/rel).read_bytes()))==h
        store[cell] = {k:v for k,v in data.items() if k!='source_sha'}
    assert observations=={'new':22624,'original_benchmark':11296}
    packed=gzip.compress(json.dumps(all_rows,separators=(',',':'),sort_keys=True).encode(),mtime=0)
    (PAPER/'data/d4-formal-mechanism-pairs.json.gz').write_bytes(packed)
    out=dict(cells=store,records_sha256=digest(packed),seeds=sorted(seeds),source_sha256=digest((folder/'FINAL.json').read_bytes()),counts=observations,
             fields=['model','task','question_key','seed','host','prompt_id_sha','arms'],arm_fields=['correct','generated_tokens','cap','GPU_UUID','result_sha','native_sha'])
    (PAPER/'data/d4-formal-mechanism.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')

def signed(val):
    return f'{val:+.2f}'.replace('-',r'\textminus{}')

def render():
    data=load(PAPER/'data/d4-formal-mechanism.json')['cells']
    rows=[]
    for i,(model,label,task,task_label,nq) in enumerate(SETTINGS):
        if i==2:rows.append(r'\midrule')
        arms=data[model+'.'+task]['arms'];b=arms['B']
        cols=[label if i%2==0 else '',task_label,f"{nq*8:,}",f"{b['correct']:,}",f"{b['mean']:,.0f}"]
        for name in ('D','C','R'):
            v=arms[name];cols.extend([signed(v['delta_pp']),f"{v['compression']:.2f}".replace('-',r'\textminus{}')])
        rows.append(' & '.join(cols)+r'\\')
    (PAPER/'tables/d4-formal-mechanism-rows.tex').write_text('\n'.join(rows)+'\n')
    detail=[r'\begin{table*}[t]\centering\small',r'\begin{tabular}{lllrrrrrr}\toprule',
            r'Model & Task & Condition & Correct & Accuracy (\%) & Mean tokens & Cap & Gain & Loss\\\midrule']
    names={'B':'Unedited','D':'Previous, learned','C':'Current, learned','R':'Previous, random'}
    for i,(model,label,task,task_label,nq) in enumerate(SETTINGS):
        if i: detail.append(r'\midrule')
        arms=data[model+'.'+task]['arms']
        for j,a in enumerate(ARMS):
            v=arms[a]
            cells=[label if j==0 else '',task_label if j==0 else '',names[a],f"{v['correct']:,}/{v['n']:,}",f"{v['accuracy']:.2f}",f"{v['mean']:,.1f}",str(v['caps']),str(v['gains']),str(v['losses'])]
            detail.append(' & '.join(cells)+r'\\')
    detail.extend([r'\bottomrule\end{tabular}',r'\caption{Full-task ablation. Gain and loss count correctness flips relative to the paired baseline on the same host. All capped outputs count toward both accuracy and generated length.}\label{tab:formal-mechanism-outcomes}\end{table*}'])
    (PAPER/'tables/d4-formal-mechanism-outcomes.tex').write_text('\n'.join(detail)+'\n')
    d=[x['arms'] for x in data.values()]
    def shorter(a):return sum(v['D']['total_tokens']<v[a]['total_tokens'] for v in d)
    number=['zero','one','two','three','four']
    def span(values):
        return '$'+f'{min(values):+.2f}'+'$ to $'+f'{max(values):+.2f}'+'$'
    differences=[v['D']['compression']-v['R']['compression'] for v in d]
    text=[r'\paragraph{Direction at a fixed address.} With the predecessor fixed, the learned direction produces shorter answers than the angle-matched random direction in '+number[shorter('R')]+' of the four settings. The difference in token savings, measured against the paired baseline, ranges from '+span(differences)+' percentage points. This comparison uses one fixed random bank per checkpoint.']
    ds=data['ds7.math500']['arms'];qw=data['q8.math500']['arms']
    md=[x['D']['mean']-x['C']['mean'] for x in (ds,qw)];ac=[x['D']['correct']-x['C']['correct'] for x in (ds,qw)]
    def delta_int(n):return '$'+f'{n:+,.0f}'+'$'
    text.append(r'\paragraph{Receiver at a fixed direction.} The predecessor edit yields shorter outputs than the current-value edit in '+number[shorter('C')]+' of four settings. On MATH500, moving the write from the cue to its predecessor changes mean length by '+delta_int(md[0])+' tokens on DS7 and '+delta_int(md[1])+' on Qwen3-8B. The corresponding changes in correct answers are '+delta_int(ac[0])+' and '+delta_int(ac[1])+' out of 4,000. Table~\\ref{tab:formal-mechanism} gives both outcomes separately on AIME24, where one draw is 0.42 percentage points.')
    (PAPER/'sections/d4-formal-mechanism-readout.tex').write_text('\n\n'.join(text)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:ingest(Path(sys.argv[1]).resolve())
    render()
