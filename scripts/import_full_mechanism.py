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
    arms=[x['arms'] for x in data.values()]
    gap=lambda control:[v['D']['compression']-v[control]['compression'] for v in arms]
    wr,rr=gap('C'),gap('R')
    count=lambda control:sum(v['D']['total_tokens']<v[control]['total_tokens'] for v in arms)
    wins=lambda n:'all four settings' if n==4 else str(n)+' of four settings'
    qualified=lambda name:sum(v[name]['pass_both'] for v in arms)
    text=[r'\paragraph{Direction at a fixed address.} At the predecessor, the learned direction saves more tokens than the angle-matched random direction in '+wins(count('R'))+f'. The difference in compression ranges from {min(rr):.2f} to {max(rr):.2f} percentage points. The random direction saves at most '+f"{max(v['R']['compression'] for v in arms):.2f}"+r'\% with the tested banks.']
    same=[v['strata']['four_same_gpu'] for v in data.values()]
    if all(z['D']['n'] and z['D']['total_tokens']<z['R']['total_tokens'] for z in same):
        text[0]+=' Restricting each setting to samples for which all four arms ran on the same physical GPU preserves this ordering.'
    ds=data['ds7.aime24']['arms'];qw=data['q8.math500']['arms']
    text.append(r'\paragraph{Receiver at a fixed direction.} Writing to the predecessor gives stronger compression in '+wins(count('C'))+f', with differences of {min(wr):.2f} to {max(wr):.2f} points relative to writing to the cue. The current-value edit meets both operating targets in {qualified("C")}/4 settings and the predecessor edit in {qualified("D")}/4. On DS7/AIME24, the predecessor and current-value edits answer '+f"{ds['D']['correct']} and {ds['C']['correct']} of 240 draws correctly, against {ds['B']['correct']} for the paired baseline. On Qwen3-8B/MATH500, writing to the predecessor saves {qw['C']['mean']-qw['D']['mean']:,.0f} additional tokens per answer and changes the correct count from {qw['C']['correct']:,} to {qw['D']['correct']:,}.")
    (PAPER/'sections/d4-formal-mechanism-readout.tex').write_text('\n\n'.join(text)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:ingest(Path(sys.argv[1]).resolve())
    render()
