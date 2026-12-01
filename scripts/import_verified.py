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
    shifts=[]
    for model,label in LABELS.items():
        for arm in METHODS:
            old=values[f'{model}.{arm}.原八采样'];new=values[f'{model}.{arm}.新八采样']
            both=values[f'{model}.{arm}.合并十六采样']
            anchor=manuscript['rows'][model+'.aime25'][arm]
            assert old[0]==anchor['correct'] and old[2]==anchor['total_tokens']
            assert old[1]==new[1]==240 and both[:3]==[old[0]+new[0],480,old[2]+new[2]]
            rows.append(f'{label} & {arm} & {new[0]} & {new[2]/240:,.0f} & {new[4]:+.2f} & {new[5]:.2f}'+chr(92)*2)
        paired={}
        for a in ('B','G'):
            paired[a]={}
            for f in folder.rglob('VERIFIED80.json'):
                if f.parent.name!=a or not f.parent.parent.name.startswith(model+'_'):continue
                for row in load(f)['rows']:
                    key=(row[0],row[1])
                    assert key not in paired[a]
                    paired[a][key]=row
        assert paired['B'].keys()==paired['G'].keys() and len(paired['B'])==240
        net={}
        gains=losses=base_caps=g_caps=0
        for key,x in paired['B'].items():
            y=paired['G'][key];assert x[5]==y[5]
            delta=int(y[2])-int(x[2]);gains+=delta>0;losses+=delta<0
            base_caps+=x[4];g_caps+=y[4];net[key[0]]=net.get(key[0],0)+delta
        assert len(net)==30 and gains-losses==values[f'{model}.G.新八采样'][0]-values[f'{model}.B.新八采样'][0]
        shifts.append(f'{label} & {gains} & {losses} & {sum(v>0 for v in net.values())} / {sum(v==0 for v in net.values())} / {sum(v<0 for v in net.values())} & {base_caps} / {g_caps}'+chr(92)*2)
    text=r'''\clearpage
\section{Selected AIME25 Replication}\label{app:repeat}
The main table retains the original eight samples per question. We repeated both AIME25 settings with eight fresh seeds and fresh paired baselines. The same 30 problems, checkpoint weights, tokenizers, direction banks, grading and full output budget were used. The repeat ran on a second H800 node, with each question's methods paired on the same GPU. Only AIME25 questions were in the repeat's queue. It measures variation under this repeated protocol, including a change in batching context. The two settings were selected after seeing the original accuracy losses.
\begin{table}[ht]\centering\small\setlength{\tabcolsep}{2.2pt}
\begin{tabular}{llrrrr}\toprule
Model & Arm & Correct & Tokens & $\Delta A$ & $C$\\\midrule
''' + '\n'.join(rows)+r'''
\bottomrule\end{tabular}
\caption{Independent AIME25 repeat. Correct counts are out of 240; Tokens is mean generated length. Accuracy differences and compression use the fresh baseline.}\end{table}

\newpage
\paragraph{Pooling both rounds.} With 480 responses per method per checkpoint, G saves 16.73\% on DS7 and 17.71\% on Q8, with accuracy changes of $-3.75$ and $-5.625$ points. Lin saves 7.37\% and 1.82\%, respectively, at changes of $-4.17$ and $-2.71$ points. These are estimates over more draws on the same questions.

\paragraph{Paired answer changes.}
A small net accuracy difference can hide changes in both directions. Table~\ref{tab:repeat-flips} counts instances in which only one member of a fresh baseline--intervention pair was correct. It also aggregates the eight pairs for each problem to show how many problems improved, tied or declined. In DS7 the two types of flips almost balance in this round. In Q8, twice as many flips lose an originally correct answer as recover an incorrect one.
\begin{table}[ht]\centering\small\setlength{\tabcolsep}{3pt}
\begin{tabular}{lrrrr}\toprule
Model & Gains & Losses & Per question & Capped\\\midrule
'''+'\n'.join(shifts)+r'''
\bottomrule\end{tabular}
\caption{Paired changes in the fresh eight seeds on AIME25. Per question gives improved / tied / declined counts. Capped gives counts for B / G at 32,768 tokens.}\label{tab:repeat-flips}
\end{table}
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
