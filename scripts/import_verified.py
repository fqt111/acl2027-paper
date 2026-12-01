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
    if (final['method_cells'], final['new_outputs'], final['base_new_outputs'],
        final.get('extra_replacement_outputs'), final.get('superseded_outputs'),
        final.get('distinct_generations')) != (40, 51072, 0, 960, 960, 52032):
        raise ValueError('The new benchmark is incomplete.')
    if final['table_sha'] != digest(source) or final['protocol_sha'] != digest(folder/'PROTOCOL.json'):
        raise ValueError('The result or protocol changed.')
    report, manuscript = load(source), load(DATA)
    selected=manuscript['aime25_selection']
    if final.get('aime25_repeat_sha') != selected['accepted_sha256'] or report.get('aime25_repeat_sha') != selected['accepted_sha256']:
        raise ValueError('Comparison does not reference the current eight-seed AIME25 baseline.')
    if report['old_table_sha'] != manuscript['source_sha256'] or report['verified_new_cells'] != 40:
        raise ValueError('Baseline identity or coverage differs.')
    assert set(report['cells']) == set(manuscript['rows']) and len(report['cells']) == 20
    for cell, methods in report['cells'].items():
        dst = manuscript['rows'][cell]
        base = dst['B']
        if cell in selected['cells'] and set(report['selected_seed_sets'][cell]) != set(selected['seeds']):
            raise ValueError(f'Wrong replacement seeds for {cell}')
        for a in METHODS:
            ref=report['controls'][cell][a]
            assert all(ref[k]==dst[a][k] for k in ('n','correct','total_tokens')), (cell,a)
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
    parser.add_argument('study',choices=('comparison','repeat'))
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    (comparison if args.study=='comparison' else repeat)(args.folder)
