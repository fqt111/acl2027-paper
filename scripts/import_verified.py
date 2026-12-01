"""Import a finished study's aggregate results; the accepted original table is preserved."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'benchmark.json'
LABELS = {'ds7': 'DS7', 'q8': 'Qwen3-8B'}
METHODS = ('B', 'G', 'Lin')
def load(f):
    return json.loads(f.read_bytes())
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def save(f, obj):
    f.write_text(json.dumps(obj, sort_keys=True, indent=2) + '\n')

def comparison(folder):
    final = load(folder/'FINAL_ACCEPTANCE.json')
    source = folder/'TABLE.json'
    if (final['method_cells'], final['new_outputs'], final['base_new_outputs']) != (40, 51072, 0):
        raise ValueError('The new benchmark is incomplete.')
    if final['table_sha'] != digest(source) or final['protocol_sha'] != digest(folder/'PROTOCOL.json'):
        raise ValueError('The result or protocol changed.')
    report, manuscript = load(source), load(DATA)
    if report['old_table_sha'] != manuscript['source_sha256'] or report['verified_new_cells'] != 40:
        raise ValueError('Baseline identity or coverage differs.')
    assert set(report['cells']) == set(manuscript['rows']) and len(report['cells']) == 20
    for cell, methods in report['cells'].items():
        dst = manuscript['rows'][cell]
        base = dst['B']
        assert set(methods) == {'NoWait','SEAL'}
        for name, obs in methods.items():
            assert obs['n'] == base['n'] and 0 <= obs['correct'] <= obs['n']
            assert 0 < obs['total_tokens'] <= 32768*obs['n']
            assert abs(obs['delta_pp']-100*(obs['correct']-base['correct'])/base['n']) < 1e-7
            assert abs(obs['compression']-100*(1-obs['total_tokens']/base['total_tokens'])) < 1e-7
            dst[name] = {k:obs[k] for k in ('n','correct','total_tokens')}
    summaries=[]
    for method in ('NoWait','SEAL'):
        pairs=[(row[method],row['B']) for row in manuscript['rows'].values()]
        count=sum(x['n'] for x,b in pairs)
        assert count==25536
        tokens=sum(x['total_tokens'] for x,b in pairs)
        bt=sum(b['total_tokens'] for x,b in pairs)
        difference=sum(x['correct']-b['correct'] for x,b in pairs)
        passed=sum(100*(b['total_tokens']-x['total_tokens'])>=15*b['total_tokens']
                   and 100*(x['correct']-b['correct'])>=-2*x['n'] for x,b in pairs)
        summaries.append(f"{method} gives {100*(1-tokens/bt):.2f}\\% token compression "
                         f"and a {100*difference/count:+.2f}-point accuracy change, "
                         f"meeting both targets in {passed}/20 settings.")
    (ROOT/'sections'/'completed_baselines.tex').write_text(' '.join(summaries)+chr(10))
    manuscript['nowait_seal_accepted_sha256'] = digest(folder/'FINAL_ACCEPTANCE.json')
    save(DATA,manuscript)
    (ROOT/"tables"/"full-baselines.flag").write_text("40 verified method cells\n")

def repeat(folder):
    final = load(folder/'FINAL.json')
    manuscript = load(DATA)
    assert final['outputs']==1920 and final['source']==manuscript['source_sha256']
    assert final['protocol_sha']==digest(folder/'PROTOCOL.json')
    assert len(list(folder.rglob('VERIFIED80.json')))==24
    values=final['rows']
    rows=[]
    for model,label in LABELS.items():
        for arm in METHODS:
            old=values[f'{model}.{arm}.原八采样'];new=values[f'{model}.{arm}.新八采样']
            both=values[f'{model}.{arm}.合并十六采样']
            anchor=manuscript['rows'][model+'.aime25'][arm]
            assert old[0]==anchor['correct'] and old[2]==anchor['total_tokens']
            assert old[1]==new[1]==240 and both[:3]==[old[0]+new[0],480,old[2]+new[2]]
            rows.append(f'{label} & {arm} & {old[0]} & {new[0]} & {new[2]/240:,.0f} & {new[4]:+.2f} & {new[5]:.2f} & {both[4]:+.2f} & {both[5]:.2f}'+r'\\')
    text=r'''\section{Selected AIME25 Replication}
The main table retains the original eight samples per question. We repeated both AIME25 settings with eight fresh seeds and fresh paired baselines. The same 30 problems, checkpoint weights, tokenizers, direction banks, grading and full output budget were used. The repeat ran on a second H800 node, with each question's methods paired on the same GPU. Only AIME25 questions were in the repeat's queue. It measures variation under this repeated protocol, including a change in batching context. The two settings were selected after seeing the original accuracy losses.
\begin{table*}[t]\centering\small
\begin{tabular}{llrr rrr rr}\toprule
&&\multicolumn{2}{c}{Correct / 240}&\multicolumn{3}{c}{Fresh eight seeds}&\multicolumn{2}{c}{Pooled 16 seeds}\\
Model & Method & Original & Fresh & Mean tokens & $\Delta A$ & $C$ & $\Delta A$ & $C$\\\midrule
''' + '\n'.join(rows)+r'''
\bottomrule\end{tabular}
\caption{Independent AIME25 repeat. Each accuracy difference and token compression is relative to the baseline for the indicated seeds. Pooling doubles the samples per question and retains the same 30 questions.}\end{table*}
'''
    (ROOT/'sections'/'replication.tex').write_text(text)
    save(ROOT/'data'/'aime25_repeat.json',dict(
        accepted_sha256=digest(folder/'FINAL.json'),counts={k:v for k,v in values.items() if k.split('.')[1] in METHODS}))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('study',choices=('comparison','repeat'))
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    (comparison if args.study=='comparison' else repeat)(args.folder)
