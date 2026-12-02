"""Publish a completed width study, verifying the selected five and subsequent fifteen separately."""
import gzip
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

PAPER=Path(__file__).resolve().parents[1]
SIZES={'aime24':240,'aime25':240,'amc':320,'math500':4000,'gpqa':1584}
MODELS=('ds15','ds7','q8','qwq32')
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())


def summarize(rows):
    rows=list(rows)
    n=sum(r['n'] for r in rows)
    delta=100*(sum(r['correct']-r['baseline_correct'] for r in rows))/n
    comp=100*(1-sum(r['total_tokens'] for r in rows)/sum(r['baseline_tokens'] for r in rows))
    return dict(n=n,cells=len(rows),joint=sum(r['pass_both'] for r in rows),delta=delta,comp=comp)


def verify_rule(cells):
    def score(k):
        subset=[r for cell,r in cells.items() if cell.endswith('.D'+str(k))]
        assert len(subset)==5
        d=[Fraction(100*(r['correct']-r['baseline_correct']),r['n']) for r in subset]
        c=[Fraction(100*(r['baseline_tokens']-r['total_tokens']),r['baseline_tokens']) for r in subset]
        return sum(a>=-2 and b>=15 for a,b in zip(d,c)),-sum(max(0,-2-a) for a in d)/5,sum(c)/5,-k
    return max(range(2,6),key=score)


def publish(folder):
    accepted=read(folder/'FINAL_ACCEPTED.json');source=read(folder/'PAIRED_RESULTS.json')
    winner=read(folder/'SELECTED.json');protocol=read(folder/'SELECTION_PROTOCOL.json');k=winner['width']
    assert accepted['width']==source['width']==k==verify_rule(winner['cells'])
    assert H(folder/'PAIRED_RESULTS.json')==accepted['table_sha'] and H(folder/'SELECTED.json')==accepted['selection_sha']
    assert H(folder/'SELECTION_PROTOCOL.json')==accepted['protocol']==winner['rule']
    baseline=read(PAPER/'data/benchmark.json')
    assert protocol['selected_controls']==baseline['active_control_table_sha256']
    rows=source['cells'];assert set(rows)=={m+'.'+t for m in MODELS for t in SIZES}
    for cell,r in rows.items():
        m,t=cell.split('.');b=baseline['rows'][cell]['B']
        assert (r['n'],r['baseline_correct'],r['baseline_tokens'])==(b['n'],b['correct'],b['total_tokens'])
        assert r['n']==SIZES[t] and (r['group']=='selection')==(cell in protocol['cells'])
        pairfile=folder/'PAIR_SOURCES'/m/(t+'.json.gz');assert H(pairfile)==r['pairs_sha256']
        pairs=json.loads(gzip.decompress(pairfile.read_bytes()))['entries']
        pairmap={(x[0],x[1]):x for x in pairs}
        assert len(pairs)==len(pairmap)==r['n']
        seen=set();tokens=correct=0
        for rel,digest in r['source_sha256'].items():
            path=Path(rel);assert not path.is_absolute() and '..' not in path.parts
            f=folder.parent/path;raw=gzip.decompress(f.read_bytes());assert hashlib.sha256(raw).hexdigest()==digest
            d=json.loads(raw);assert d['plan_sha']==H(f.parent.parent/'PLAN.json')
            assert d['roster_sha']==hashlib.sha256(gzip.decompress((f.parent.parent/'ROSTER.json.gz').read_bytes())).hexdigest()
            for x in d['rows']:
                key=x[0],x[1];assert key not in seen and x[9:11]==pairmap[key][8:10] and x[3]==pairmap[key][3]
                seen.add(key);tokens+=x[4];correct+=bool(x[5])
        assert seen==set(pairmap) and (tokens,correct)==(r['total_tokens'],r['correct'])
    stats={g:summarize(r for r in rows.values() if r['group']==g) for g in ('selection','additional')}
    stats['all']=summarize(rows.values())
    assert (stats['selection']['n'],stats['additional']['n'],stats['all']['n'])==(6384,19152,25536)
    def display_change(v):
        if not v:return 'no change in accuracy'
        return f"a {abs(v):.2f} percentage-point {'gain' if v>0 else 'decrease'} in accuracy"
    def length(v):return f"{abs(v):.2f}\\% {'fewer' if v>=0 else 'more'} generated tokens"
    full=stats['all'];later=stats['additional']
    width_word={2:'two',3:'three',4:'four',5:'five'}[k]
    payload=dict(width=k,mask=winner['mask'],source=H(folder/'FINAL_ACCEPTED.json'),rule=winner['rule'],
                 stats=stats,cells={c:{i:v for i,v in r.items() if i!='source_sha256'} for c,r in rows.items()},
                 widths=winner['cells'],selection_cells=protocol['cells'])
    # Some runs have a separately certified pilot-only execution binding.
    binding_file=PAPER/'data/selected-pilot-binding.json'
    if binding_file.is_file():
        binding=read(binding_file)
        if binding['selection_sha256']==accepted['selection_sha']:
            addendum=folder/'PILOT_ROUNDING_ADDENDUM.json'
            assert H(addendum)==binding['receipt_sha256']
            proof=read(addendum)
            assert proof['selection_sha']==accepted['selection_sha'] and proof['rows']==binding['lanes']
            assert proof['original_production_samples_repeated']==0
            payload['pilot_execution_binding']=binding['receipt_sha256']
    (PAPER/'data/selected-width.json').write_text(json.dumps(payload,indent=2,sort_keys=True)+'\n')
    (PAPER/'tables/selected-config.tex').write_text(r'\renewcommand{\reportWidth}{'+str(k)+'}\n')
    (PAPER/'sections/selected-abstract.tex').write_text(f"With {width_word} shared trigger IDs, the cache-matched edit uses {length(full['comp'])} than baseline with {display_change(full['delta'])}, pooling eight samples per question across four checkpoints and five benchmarks. It saves at least 15\\% of generated tokens at an accuracy cost of at most two points in {full['joint']} of 20 settings.\n")
    exceptions = [(cell, row) for cell,row in rows.items() if not row['pass_both']]
    names_full = {'ds15':'R1-1.5B','ds7':'R1-7B','q8':'Qwen3-8B','qwq32':'QwQ-32B'}
    tasks_full = {'aime24':'AIME24','aime25':'AIME25','amc':'AMC23','gpqa':'GPQA-Diamond','math500':'MATH500'}
    failures_text = ''
    if exceptions and all(row['compression'] >= 15 for row in rows.values()):
        pieces = []
        for cell,row in sorted(exceptions, key=lambda v:v[1]['delta_pp']):
            m,t = cell.split('.')
            pieces.append(f"{names_full[m]} on {tasks_full[t]} ({row['baseline_correct']} to {row['correct']} correct out of {row['n']:,})")
        labels = ', '.join(pieces[:-1])+', and '+pieces[-1] if len(pieces)>1 else pieces[0]
        failures_text = r'\paragraph{Where the accuracy target fails.}'+'\n'+f"Every setting cleared the token target. The exceptions on accuracy were {labels}."
        worst_key,worst = min(exceptions,key=lambda entry:entry[1]['delta_pp'])
        m,t = worst_key.split('.')
        failures_text += f" On {names_full[m]} {tasks_full[t]}, the edit lost {worst['lost']} formerly correct responses and recovered {worst['gained']}.\n\n"
    (PAPER/'sections/selected-main-results.tex').write_text(
        r'\paragraph{Cost and correctness.}'+'\n'+f"With the same {width_word} cue IDs across checkpoints and tasks, the cache-matched edit uses {length(full['comp'])} with {display_change(full['delta'])} across 25,536 matched outputs. It meets both operating targets in {full['joint']} of 20 settings. On the fifteen settings outside the width comparison it meets both targets in {later['joint']}, with {length(later['comp'])} and {display_change(later['delta'])}. "
        +r'Appendix~\ref{app:width} reports the width comparison and the group sizes. At a matched width of six, D saved 33.99\% of tokens with a 0.94-point accuracy decrease; G saved 23.17\% with a 0.38-point decrease. This same-width comparison isolates the choice of estimator as a whole. Narrowing D changes the trigger policy as well.'+'\n\n'+failures_text+r'\input{sections/completed_baselines}'+'\n')
    names={'ds7.aime24':'DS7 AIME24','ds7.math500':'DS7 MATH500','q8.aime25':'Q8 AIME25','q8.amc':'Q8 AMC23','q8.gpqa':'Q8 GPQA-D'}
    tex=[r'\begin{table*}[t]\centering\normalsize',r'\begin{tabular}{lrrrrrrrr}\toprule',
         r'&\multicolumn{2}{c}{D2}&\multicolumn{2}{c}{D3}&\multicolumn{2}{c}{D4}&\multicolumn{2}{c}{D5}\\',
         r'Setting & $\Delta A$ & $C$ & $\Delta A$ & $C$ & $\Delta A$ & $C$ & $\Delta A$ & $C$\\\midrule']
    for c in protocol['cells']:
        vals=[names[c]]
        for w in range(2,6):
            r=winner['cells'][c+'.D'+str(w)];vals.extend([f"{r['delta_pp']:+.2f}",f"{r['compression']:.2f}"])
        tex.append(' & '.join(vals)+r'\\')
    tex.extend([r'\bottomrule\end{tabular}',r'\caption{Cache-matched trigger widths. Each entry compares eight paired samples per question with the common baseline. Accuracy change is in percentage points; compression is in percent. These five settings selected D'+str(k)+r' for the initial twenty-setting evaluation.}\label{tab:initial-width}\end{table*}'])
    (PAPER/'tables/width-ablation.tex').write_text('\n'.join(tex)+'\n')


if __name__=='__main__':
    publish(Path(sys.argv[-1]).resolve())
