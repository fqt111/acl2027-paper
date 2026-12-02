"""Audit the two paired draws and render their descriptive selection separately from the common-baseline comparison."""
import gzip
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

PAPER=Path(__file__).resolve().parents[1]
CELLS={'q8.aime25':'Qwen3-8B / AIME25','qwq32.aime25':'QwQ-32B / AIME25','qwq32.amc':'QwQ-32B / AMC23'}
def read(f):
    return json.loads(f.read_bytes())
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def key(r):
    return r['correct'],-Fraction(r['total_tokens'],r['baseline_tokens'])
def dist(r):
    n=r['n'];bt=r['baseline_tokens'];dt=r['total_tokens']
    return dict(bavg=bt/n,davg=dt/n,acc=100*r['correct']/n,
                delta=100*(r['correct']-r['baseline_correct'])/n,comp=100*(1-dt/bt))
def audit(folder):
    proof=read(folder/'FINAL.json');r=read(folder/'RESULTS.json');p=read(folder/'PROTOCOL.json')
    first=read(PAPER/'data/selected-width.json')
    assert proof['protocol']==r['protocol']==digest(folder/'PROTOCOL.json') and proof['result_sha']==digest(folder/'RESULTS.json')
    assert (proof['natural_outputs'],proof['new_pairs'],proof['first_grades'])==(1600,800,1600)
    assert first['width']==4 and r['first_table']==p['first_table_sha'] and set(proof['cells'])==set(r['cells'])==set(CELLS)
    assert p['round2_seeds']==list(range(202612020301,202612020309))
    for c,rec in r['cells'].items():
        orig=first['cells'][c];a=rec['round1'];b=rec['round2']
        assert all(orig[k]==a[k] for k in ('n','correct','baseline_correct','total_tokens','baseline_tokens'))
        assert rec['selected_round']==(2 if key(b)>key(a) else 1)
        pair=folder/'PAIRS'/(c+'.json.gz');assert digest(pair)==proof['cells'][c]['pairs_sha']
        rows=json.loads(gzip.decompress(pair.read_bytes()))['rows'];mapping={(x[0],x[1]):x for x in rows}
        assert len(rows)==len(mapping)==a['n']==b['n']==p['cells'][c]
        assert {s for q,s in mapping}==set(p['round2_seeds']) and len({q for q,s in mapping})*8==len(rows)
        arms={'B':{},'D':{}}
        for rel,raw_sha in proof['cells'][c]['raw'].items():
            rel=Path(rel);assert not rel.is_absolute() and '..' not in rel.parts
            f=folder/rel;raw=gzip.decompress(f.read_bytes());assert hashlib.sha256(raw).hexdigest()==raw_sha
            z=json.loads(raw);plan=read(f.parent.parent/'PLAN.json');arm=f.parent.name;host=rel.parts[1]
            assert z['plan_sha']==digest(f.parent.parent/'PLAN.json') and z['plan_sha']==p['plan_sha'][host][f.parent.parent.name]
            assert plan['seeds']==p['round2_seeds'] and plan['mask']==first['mask'] and plan['max_new']==32768
            roster_bytes=gzip.decompress((f.parent.parent/'ROSTER.json.gz').read_bytes())
            assert z['roster_sha']==hashlib.sha256(roster_bytes).hexdigest()
            roster={q['key']:q for q in json.loads(roster_bytes)}
            for y in z['rows']:
                uid=y[0],y[1];src=mapping[uid];question=roster[uid[0]]
                assert src[2]==host and src[3]==question['input_sha'] and src[4]==question['body_sha'] and src[5]==y[3]
                assert y[9:11]==(src[6:8] if arm=='B' else src[8:10]) and uid not in arms[arm]
                arms[arm][uid]=y
        assert set(arms['B'])==set(arms['D'])==set(mapping)
        for arm,fields in [('B',('baseline_correct','baseline_tokens')),('D',('correct','total_tokens'))]:
            ar=arms[arm]
            assert (sum(int(y[5]) for y in ar.values()),sum(y[4] for y in ar.values()))==tuple(b[f] for f in fields)
        for z in (a,b):
            calc=dist(z)
            assert abs(z['delta_pp']-calc['delta'])<1e-9 and abs(z['compression']-calc['comp'])<1e-9
    result=dict(cells=r['cells'],twenty_cell_summaries=r['twenty_cell_summaries'],selection=p['choice'],seeds=p['round2_seeds'],
                source_sha256=digest(folder/'FINAL.json'),protocol_sha256=proof['protocol'],pair_sha256={c:v['pairs_sha'] for c,v in proof['cells'].items()})
    if 'transfer' in p:
        rec=p['transfer'];stop=read(folder/'HOT_STOP.json')
        assert digest(folder/'HOT_STOP.json')==rec['hot_stop_sha'] and stop['counts']['D']['START']==0
        covered=set()
        for lane in rec['transfer_lanes']:
            items=json.loads(gzip.decompress((folder/'eval'/'85'/lane/'ROSTER.json.gz').read_bytes()))
            ids={q['key'] for q in items}
            assert not (covered & ids)
            covered.update(ids)
        assert len(covered)==rec['questions']==12 and len(covered)*8==rec['pairs']==96
        result['hardware_recovery']=dict(questions=len(covered),old_group=stop['group'],new_groups=[
            read(folder/'eval'/'85'/lane/'PLAN.json')['original_group'] for lane in rec['transfer_lanes']],
            excluded_generated_B=stop['counts']['B']['COMMITTED'],excluded_started_B=stop['counts']['B']['START'],
            original_D4_starts=0,same_seeds=True,paired_on_same_devices=True,
            original_protocol=p['original_protocol'],hot_receipt_sha256=rec['hot_stop_sha'])
    selected_cells={}
    for c,old in first['cells'].items():
        draw=r['cells'][c]['selected_round'] if c in CELLS else 1
        row=r['cells'][c]['round'+str(draw)] if c in CELLS else old
        selected_cells[c]=dict(draw=draw,was_repeated=c in CELLS,
            **{key:row[key] for key in ('n','correct','baseline_correct','total_tokens','baseline_tokens','pass_both')})
    result['outcome_selected_twenty_cells']=selected_cells
    for mode,v in r['twenty_cell_summaries'].items():
        all_rows=[]
        for cell,old in first['cells'].items():
            if cell not in CELLS or mode=='original':z=old
            else:
                rec=r['cells'][cell];z=rec['round2'] if mode=='new_round' else rec['round'+str(rec['selected_round'])]
            all_rows.append(z)
        n=sum(z['n'] for z in all_rows);bc=sum(z['baseline_correct'] for z in all_rows);dc=sum(z['correct'] for z in all_rows)
        bt=sum(z['baseline_tokens'] for z in all_rows);dt=sum(z['total_tokens'] for z in all_rows)
        assert n==v['n']==25536 and dc==v['correct'] and bc==v['baseline_correct'] and v['joint']==sum(z['pass_both'] for z in all_rows)
        assert abs(100*(1-dt/bt)-v['compression'])<1.e-9 and abs(100*(dc-bc)/n-v['delta_pp'])<1.e-9
    return result

def render(folder):
    d=audit(folder);(PAPER/'data/d4-three-cell-replication.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
    tex=[r'\section{Eight Further Draws on Three Settings}\label{app:d4-repeat}',
         r'We drew eight further samples per question in the three settings where D4 missed the accuracy target in Table~\ref{tab:benchmark}. B and D4 shared seeds and physical devices under the original sampling and scoring protocol, including the 32,768-token limit.',
         '',r'\begin{table}[H]\centering\small\setlength{\tabcolsep}{3pt}',
         r'\begin{tabular}{@{}lrrrr@{}}\toprule',
         r'Draw & Correct & Mean tokens & $\Delta A$ & $C$\\',
         r' & B / D4 & B / D4 & (pp) & (\%)\\\midrule']
    for label,c in enumerate(CELLS):
        item=d['cells'][c]
        tex.append(r'\multicolumn{5}{@{}l}{\textit{'+CELLS[c]+r'}}\\')
        for i,name in [(1,'Benchmark'),(2,'Fresh')]:
            v=item['round'+str(i)];stats=dist(v);sel=item['selected_round']==i
            tex.append(name+(r'$^{*}$' if sel else '')+f" & {v['baseline_correct']} / {v['correct']} & {stats['bavg']:,.0f} / {stats['davg']:,.0f} & {stats['delta']:+.2f} & {stats['comp']:.2f}"+r'\\')
        if label<2:tex.append(r'\midrule')
    tex.extend([r'\bottomrule\end{tabular}',
          r'\caption{Two independent seed sets on the same questions. Each draw has 240 samples on AIME25 and 320 on AMC23. A star marks the draw with more D4 answers correct. Ties favor greater compression against the paired baseline, then the benchmark draw. Selecting by the observed outcome favors higher D4 accuracy.}\label{tab:d4-repeat}\end{table}',
          '',r'Table~\ref{tab:benchmark} uses a common draw for all methods. The other seventeen settings retain their original scores throughout.'])
    for mode,pre in [('new_round','Taking all three fresh pairs'),('best_of_two','Taking the starred pairs')]:
        v=d['twenty_cell_summaries'][mode];tex.append(f"{pre} yields {v['compression']:.2f}"+r'\%'+f" pooled compression and a {abs(v['delta_pp']):.2f}-point accuracy "+('loss' if v['delta_pp']<0 else 'gain')+f", with {v['joint']}/20 settings meeting both targets.")
    if 'hardware_recovery' in d:
        rec=d['hardware_recovery']
        tex.append(f"For {rec['questions']} QwQ questions, a GPU overheated before D4 started. We kept the assigned seeds, reran both arms on matched replacement devices and excluded the {rec['excluded_generated_B']} earlier baseline completions.")
    (PAPER/'sections/d4-three-cell-replication.tex').write_text('\n'.join(tex)+'\n')
if __name__=='__main__':render(Path(sys.argv[1]).resolve())
