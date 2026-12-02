"""Audit and import paired D4 mechanism observations and render the compact table."""
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
ARMS = ('B','D','C','R')
CELLS = (('139','ds7'), ('85','q8'))

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def decode(path):
    return json.loads(path.read_bytes())

def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2)+'\n')

def ingest(root):
    proof = decode(root/'FINAL.json')
    contract = decode(root/'PROTOCOL.json')
    assert proof['outputs']==contract['outputs']==2048 and proof['protocol']==digest((root/'PROTOCOL.json').read_bytes())
    assert len(contract['seeds'])==4 and contract['questions']==64
    roster = (root/'ROSTER.json').read_bytes()
    assert digest(roster)==contract['roster_sha']
    questions={q['ordinal']:q for q in json.loads(roster)['rows']}
    result = {}
    sources = {}
    records = []
    for host, model in CELLS:
        arms = {a:{} for a in ARMS}
        for lane, binding in contract['shards'][host].items():
            d=root/'eval'/host/lane
            plan=decode(d/'PLAN.json'); raw_qs=gzip.decompress((d/'ROSTER.json.gz').read_bytes())
            assert digest(raw_qs)==binding['roster_sha'] and digest((d/'PLAN.json').read_bytes())==binding['plan_sha']
            qs={q['ordinal']:q for q in json.loads(raw_qs)}
            assert (plan['host'],plan['model'],plan['mask'],plan['seeds'])==(host,model,[14190,3983,13824,92014],contract['seeds'])
            for arm, values in arms.items():
                f=d/(arm+'.rows.json.gz');raw=gzip.decompress(f.read_bytes())
                source=digest(raw);assert source==proof['sha256'][str(f.relative_to(root))]
                frame=json.loads(raw);assert frame['plan']==binding['plan_sha'] and frame['roster']==binding['roster_sha']
                sources[str(f.relative_to(root))]=source
                for r in frame['rows']:
                    uid=r['q'],r['seed'];q=qs[uid[0]]
                    assert uid not in values and questions[uid[0]]['body_sha']==r['key']==q['key']
                    assert r['prompt']==q['input_sha'] and len(r['result'])==len(r['native'])==len(r['score'])==64
                    assert r['edits']==(0 if arm=='B' else r['cues'])
                    values[uid]=r
        expected={(q,s) for q in questions for s in contract['seeds']}
        assert all(set(v)==expected for v in arms.values()) and len(expected)==256
        for uid in sorted(expected):
            group=[arms[arm][uid] for arm in ARMS]
            assert len({(r['key'],r['prompt'],r['uuid']) for r in group})==1
            records.append(dict(model=model,q=uid[0],seed=uid[1],subject=questions[uid[0]]['subject'],
                        level=questions[uid[0]]['level'],arms=dict(zip(ARMS,group))))
        result[model]={}
        for arm in ARMS:
            z=list(arms[arm].values()); old=proof['arms'][model][arm]
            n=len(z); tokens=sum(r['n'] for r in z); correct=sum(r['correct'] for r in z)
            b=arms['B']; bt=sum(r['n'] for r in b.values());bc=sum(r['correct'] for r in b.values())
            assert (n,tokens,correct,bt,bc)==tuple(old[k] for k in ('n','tokens','correct','B_tokens','B_correct'))
            assert abs(100*(1-tokens/bt)-old['compression'])<1e-9 and abs(100*(correct-bc)/n-old['delta_pp'])<1e-9
            result[model][arm]=old
    raw=json.dumps(records,separators=(',',':'),sort_keys=True).encode()
    (PAPER/'data/d4-mechanism-pairs.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    write_json(PAPER/'data/d4-mechanism.json',dict(models=result,arms=contract['arms'],seeds=contract['seeds'],sources=sources,
             protocol_sha=proof['protocol'],member_sha=digest(roster),pair_rows_sha=digest(raw),direction_contrasts=proof['D_vs_control']))

def render():
    data=decode(PAPER/'data/d4-mechanism.json')['models']
    lines=[r'\begin{table}[t]\centering\small',r'\begin{tabular}{@{}lrrrr@{}}\toprule',
           r'& \multicolumn{2}{c}{DS7} & \multicolumn{2}{c}{Qwen3-8B}\\',
           r'\cmidrule(lr){2-3}\cmidrule(l){4-5}',
           r'Value edit & $\Delta A$ & $C$ & $\Delta A$ & $C$\\\midrule']
    for arm,name in [('D','Previous, learned'),('C','Current, learned'),('R','Previous, random')]:
        cells=[]
        for model in ('ds7','q8'):
            v=data[model][arm]
            cells.extend([f"{v['delta_pp']:+.2f}",f"{v['compression']:.2f}"])
        lines.append(name+' & '+' & '.join(cells)+r'\\')
    b=data['ds7']['B'];q=data['q8']['B']
    lines.extend([r'\bottomrule\end{tabular}',
                  r'\caption{Development pilot on 64 MATH training questions, with four paired draws per question (256 per model and arm). '+
                  f"Unedited DS7 and Qwen3-8B answer {b['correct']} and {q['correct']} correctly and average {b['mean']:,.0f} and {q['mean']:,.0f} tokens, respectively. "+
                  r'$\Delta A$ is measured in points and $C$ in percent.}\label{tab:mechanism}\end{table}'])
    (PAPER/'tables/d4-mechanism.tex').write_text('\n'.join(lines)+'\n')

    detail=[r'\begin{table*}[t]\centering\small',
            r'\begin{tabular}{llrrrrrrr}\toprule',
            r'Model & Condition & Correct / 256 & Mean tokens & Cap & Gain & Loss & Cues / draw & Edits / draw\\\midrule']
    names={'B':'Unedited','D':'Previous, learned','C':'Current, learned','R':'Previous, random'}
    for i,(model,label) in enumerate([('ds7','DS7'),('q8','Qwen3-8B')]):
        if i:detail.append(r'\midrule')
        for j,arm in enumerate(ARMS):
            v=data[model][arm]
            cells=[label if j==0 else '',names[arm],str(v['correct']),f"{v['mean']:,.1f}",str(v['caps']),str(v['gains']),str(v['losses']),f"{v['cues']/v['n']:.1f}",f"{v['edits']/v['n']:.1f}"]
            detail.append(' & '.join(cells)+r'\\')
    detail.extend([r'\bottomrule\end{tabular}',r'\caption{Development pilot endpoints on the same 64 MATH training questions. Gain and loss count paired correctness flips relative to B. Counts of eligible cues and edits cover forwarded generated tokens. The cap is 32,768 new tokens.}\label{tab:mechanism-endpoints}\end{table*}'])
    (PAPER/'tables/d4-mechanism-details.tex').write_text('\n'.join(detail)+'\n')
if __name__=='__main__':
    if len(sys.argv)>1:ingest(Path(sys.argv[1]).resolve())
    render()
