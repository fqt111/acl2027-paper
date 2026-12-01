"""Import verified cells, keeping the selected question/seed pairs intact."""
import argparse
import gzip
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

def verify_comparison_cell(folder, report, manuscript, cell, method):
    """Recompute the counts from scored rows linked to their B/G pairing ledger."""
    model, task = cell.split('.')
    replacement = cell in manuscript['aime25_selection']['cells']
    root = folder if replacement else folder.parent/'H800_NOWAIT_SEAL_ROLL32_20261201'
    ledger_rel = Path('PAIRED_SOURCES')/model/method/(task+'.json.gz')
    ledger_path = root/ledger_rel
    expected_sha = (report['replacement_pairing_refs'][cell+'.'+method] if replacement
                    else report['pairing_sources'][str(ledger_rel)])
    ledger_bytes = ledger_path.read_bytes()
    if hashlib.sha256(ledger_bytes).hexdigest() != expected_sha:
        raise ValueError(f'Pairing ledger changed: {cell} {method}')
    rows = json.loads(gzip.decompress(ledger_bytes))['rows']
    ledger = {(r['question'],r['seed']):r for r in rows}
    n = manuscript['rows'][cell]['B']['n']
    assert len(ledger)==len(rows)==n
    seeds = set(report['selected_seed_sets'][cell])
    assert len(seeds)==8
    for question in {key[0] for key in ledger}:
        assert {seed for q,seed in ledger if q==question}==seeds

    seen=set()
    correct=tokens=0
    for rel, ref in report['pairing_sources'].items():
        parts=Path(rel).parts
        if replacement:
            if parts[0]!='replacement':continue
            parts=parts[1:]
        if len(parts)!=3 or parts[0].split('_')[0]!=model or parts[1:]!=(method,task+'.rows.json.gz'):continue
        raw=gzip.decompress(root.joinpath(*parts).read_bytes())
        assert hashlib.sha256(raw).hexdigest()==ref
        for q,seed,arm,old_uuid,actual_uuid,t,c,cap,raw_sha,native_sha in json.loads(raw)['rows']:
            key=q,seed
            assert key not in seen and key in ledger and method==arm and seed in seeds
            rec=ledger[key]
            assert rec['actual_uuid']==actual_uuid and rec.get('original_uuid',rec.get('old_B_G_uuid'))==old_uuid
            assert rec.get('method_raw_sha',rec.get('new_result_sha'))==raw_sha
            assert rec.get('method_native_sha',rec.get('new_native_sha'))==native_sha
            assert 0<t<=32768 and c in (0,1) and (not cap or t==32768)
            seen.add(key);correct+=c;tokens+=t
    assert seen==set(ledger)
    return dict(n=n,correct=correct,total_tokens=tokens),expected_sha

def comparison(folder, require_final=True):
    source=folder/'TABLE.json'
    snapshot=source.read_bytes()
    report=json.loads(snapshot)
    manuscript=load(DATA)
    selected=manuscript['aime25_selection']
    if report['old_table_sha']!=manuscript['source_sha256'] or report['aime25_repeat_sha']!=selected['accepted_sha256']:
        raise ValueError('Baseline identity differs from the manuscript.')
    assert set(report['cells'])==set(manuscript['rows']) and len(report['cells'])==20
    count=sum(len(methods) for methods in report['cells'].values())
    assert count==report['verified_new_cells']
    if require_final:
        final=load(folder/'FINAL_ACCEPTANCE.json')
        assert (final['method_cells'],final['new_outputs'],final['base_new_outputs'],
                final['extra_replacement_outputs'],final['superseded_outputs'],final['distinct_generations'])==(40,51072,0,960,960,52032)
        assert count==40 and final['table_sha']==hashlib.sha256(snapshot).hexdigest()
        assert final['protocol_sha']==digest(folder/'PROTOCOL.json') and final['aime25_repeat_sha']==selected['accepted_sha256']
    provenance=manuscript.setdefault('verified_comparison_cells',{})
    for cell, methods in report['cells'].items():
        dst=manuscript['rows'][cell];base=dst['B']
        assert set(methods)<=set(('NoWait','SEAL'))
        if cell in selected['cells']:
            assert set(report['selected_seed_sets'][cell])==set(selected['seeds'])
        for arm in METHODS:
            assert all(report['controls'][cell][arm][k]==dst[arm][k] for k in ('n','correct','total_tokens'))
        for arm,obs in methods.items():
            checked,ref=verify_comparison_cell(folder,report,manuscript,cell,arm)
            assert all(checked[k]==obs[k] for k in checked)
            assert abs(obs['delta_pp']-100*(checked['correct']-base['correct'])/base['n'])<1e-7
            assert abs(obs['compression']-100*(1-checked['total_tokens']/base['total_tokens']))<1e-7
            label=cell+'.'+arm
            if arm in dst:assert dst[arm]==checked and provenance.get(label)==ref
            dst[arm]=checked;provenance[label]=ref
    assert len(provenance)==count
    if not require_final:
        save(DATA,manuscript)
        return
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
    """Replace only the two named cells; prove every count from matched per-request receipts."""
    final=load(folder/'FINAL.json')
    manuscript=load(DATA)
    plan=load(folder/'PROTOCOL.json')
    assert final['outputs']==1920 and final['source']==manuscript['source_sha256']
    assert final['protocol_sha']==digest(folder/'PROTOCOL.json')
    assert plan['task']=='aime25' and len(set(plan['seeds']))==8
    seeds=set(plan['seeds'])
    receipts=list(folder.rglob('VERIFIED80.json'))
    assert len(receipts)==24
    accepted=digest(folder/'FINAL.json')
    selection=dict(accepted_sha256=accepted,protocol_sha256=final['protocol_sha'],
                   cells=[m+'.aime25' for m in LABELS],seeds=plan['seeds'])
    if 'aime25_selection' in manuscript and manuscript['aime25_selection']!=selection:
        raise ValueError('Another seed selection is already registered.')
    evidence={}; shifts={}
    for model in LABELS:
        target=manuscript['rows'][model+'.aime25']
        paired={}
        for arm in METHODS:
            instances={};sources=[]
            for f in receipts:
                if f.parent.name!=arm or not f.parent.parent.name.startswith(model+'_'):continue
                z=load(f)
                assert z['plan_sha']==digest(f.parent/'PLAN.json') and z['roster_sha']==digest(f.parent/'ROSTER.json')
                assert len(z['rows'])==80
                sources.append(digest(f))
                for row in z['rows']:
                    key=row[0],row[1]
                    assert key not in instances and row[1] in seeds
                    instances[key]=row
            assert len(sources)==3 and len(instances)==240 and len({k for k,seed in instances})==30
            assert all({s for k,s in instances if k==question}==seeds for question,_ in instances)
            if arm!='B':
                assert paired['B'].keys()==instances.keys() and all(paired['B'][k][5]==v[5] for k,v in instances.items())
            paired[arm]=instances
            c=sum(int(v[2]) for v in instances.values());n=len(instances);tokens=sum(v[3] for v in instances.values())
            assert final['rows'][model+'.'+arm+'.新八采样'][:3]==[c,n,tokens]
            dst=target[arm]
            dst.update(n=n,correct=c,total_tokens=tokens)
            b=target['B'];dst['passed']=None if arm=='B' else (100*(b['total_tokens']-tokens)>=15*b['total_tokens'] and 100*(c-b['correct'])>=-2*n)
            evidence[model+'.'+arm]=dict(correct=c,n=n,total_tokens=tokens,verified_receipts=sorted(sources))
        gains=losses=bcaps=gcaps=0;by_question={}
        for key,b in paired['B'].items():
            g=paired['G'][key];d=int(g[2])-int(b[2]);gains+=d>0;losses+=d<0
            bcaps+=b[4];gcaps+=g[4];by_question[key[0]]=by_question.get(key[0],0)+d
        shifts[model]=dict(gains=gains,losses=losses,b_caps=bcaps,g_caps=gcaps,
            questions=[sum(v>0 for v in by_question.values()),sum(v==0 for v in by_question.values()),sum(v<0 for v in by_question.values())])
    manuscript['aime25_selection']=selection
    save(DATA,manuscript)
    save(ROOT/'data'/'aime25_repeat.json',dict(selection=selection,counts=evidence,paired_changes=shifts))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('study',choices=('comparison','snapshot','repeat'))
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    if args.study=='repeat':repeat(args.folder)
    else:comparison(args.folder,require_final=args.study=='comparison')
