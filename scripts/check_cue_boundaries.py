"""Reproduce the observation figure and fixed-suffix table from the per-draw counts."""
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1] / 'data'

def unpack(path):
    with gzip.open(DATA / path, 'rt') as stream:
        return json.load(stream)

def near(actual, reported):
    np.testing.assert_allclose(actual, reported, rtol=1e-11, atol=1e-12)

def within_corr(groups):
    cross=xx=yy=0.
    for observations in groups:
        if len(observations)<2:
            continue
        x,y=np.asarray(observations,dtype=float).T
        dx=x-x.mean()
        dy=y-y.mean()
        cross+=dx@dy
        xx+=dx@dx
        yy+=dy@dy
    return cross/np.sqrt(xx*yy)

def check_opening_figure(report, sources):
    from fractions import Fraction
    from cue_counts_figure import TASKS, MODELS, load_draws, lengths_by_rank

    new = unpack('cue-count-additional-baselines.json.gz')
    assert new['tokenizer_sha256'] == sources['checkpoint_tokenizer_sha']
    assert len(new['rows']) == len({r[-1] for r in new['rows']}) == 3648
    added_models = unpack('cue-count-ds15-qwq32-baselines.json.gz')
    assert len(added_models['rows']) == len({r[-1] for r in added_models['rows']}) == 12128
    assert set(added_models['tokenizer_sha256']) == {'ds15', 'qwq32'}
    assert added_models['thinking_close_ids'] == {'ds15': 151649, 'qwq32': 151668}
    assert added_models['cue_ids'] == new['cue_ids']
    assert added_models['sources']['accepted_table_sha256'] == new['sources']['accepted_table_sha256']
    benchmark = json.loads((DATA / 'benchmark.json').read_text())['rows']
    grouped = load_draws()
    total = 0
    for model, _ in MODELS:
        for task, _, n in TASKS:
            questions = grouped[model, task]
            assert len(questions) == n
            expected_seeds = (range(202612010201, 202612010209) if task == 'aime25' and model in ('ds7','q8')
                              else range(2026111273101, 2026111273109))
            pairs = []
            ranks = []
            for key in sorted(questions):
                draws = questions[key]
                assert len(draws) == 8 and {r[0] for r in draws} == set(expected_seeds)
                by_count = defaultdict(list)
                for _, count, length, thinking, early in draws:
                    assert 0 <= early <= min(count, 1024) and count <= thinking <= length <= 32768
                    by_count[count].append(length)
                endpoints = [by_count[min(by_count)], by_count[max(by_count)]]
                pairs.append([Fraction(sum(lengths), len(lengths)) for lengths in endpoints])
                eight = []
                for count in sorted(by_count):
                    lengths = by_count[count]
                    eight.extend([Fraction(sum(lengths), len(lengths))] * len(lengths))
                ranks.append(eight)
            rendered_ranks = lengths_by_rank(questions)
            near(rendered_ranks, np.asarray(ranks, dtype=float))
            rendered = rendered_ranks[:, [0, -1]]
            near(rendered, np.asarray(pairs, dtype=float))
            if model in ('ds7','q8') and task in ('math500', 'aime24'):
                original = report['rank_series'][f'{model}.{task}']['mean_generated_tokens']
                near(rendered.mean(axis=0), [original[0], original[-1]])
            else:
                reference = benchmark[f'{model}.{task}']['B']
                assert sum(r[2] for draws in questions.values() for r in draws) == reference['total_tokens']
                assert reference['n'] == n * 8
            longer = sum(high > low for low, high in pairs)
            assert 90 <= 100 * longer / n <= 100
            total += n * 8
    assert total == 24256
    print("Verified all eight Figure 1 ranks for 24,256 answers and 3,032 model–problem pairs.")


def check():
    report = json.loads((DATA / 'cue-boundaries.json').read_text())
    sources = json.loads((DATA / 'cue-boundary-sources.json').read_text())
    for name, digest in sources['export_sha'].items():
        assert hashlib.sha256((DATA/name).read_bytes()).hexdigest() == digest
    check_opening_figure(report, sources)
    draws = unpack('cue-boundary-draws.json.gz')
    for name, entries in draws['cells'].items():
        study, model, task, arm = name.split('.')
        rows = [dict(zip(draws['columns'], values)) for values in entries]
        q = defaultdict(list)
        for r in rows:
            q[r['question_digest']].append(r)
        cell = f'{model}.{task}'
        expected = (report['dev_free'][f'{model}.{arm}'] if study == 'development' else
                    report[arm][cell] if arm in ('B','D4') else report['free_full'][cell][arm])
        size = 2 if study == 'development' else 8
        assert all(len(group) == len({r['seed'] for r in group}) == size for group in q.values())
        assert np.array_equal(np.sum([r['cue_counts'] for r in rows], axis=0), expected['counts'])
        assert np.array_equal(np.sum([r['prediction_opportunities'] for r in rows], axis=0), expected['opportunities'])
        near(np.mean([r['all_generated_tokens'] for r in rows]), expected['mean_length'])
        near(sum(expected['counts']) / len(rows), expected['cues_per_response'])
        near(100 * sum(expected['counts'][1:3]) / sum(expected['opportunities'][1:3]), expected['cue_chance_boundary'])
        if study == 'full' and arm == 'B':
            curves = []
            for group in q.values():
                points = sorted((sum(r['cue_counts']), r['all_generated_tokens']) for r in group)
                counts, lengths = np.asarray(points, dtype=float).T
                for level in set(counts):
                    tie = counts == level
                    lengths[tie] = lengths[tie].mean()
                curves.append(lengths)
            near(np.mean(curves,axis=0),report['rank_series'][cell]['mean_generated_tokens'])
            counts=[[(sum(r['cue_counts']),r['all_generated_tokens']) for r in group] for group in q.values()]
            dens=[[(1000*sum(r['cue_counts'])/sum(r['prediction_opportunities']),r['all_generated_tokens']) for r in group] for group in q.values()]
            early=[[(r['cues_in_first_1024_thinking_tokens'],r['all_generated_tokens']-1024) for r in group if sum(r['prediction_opportunities'])>=1024] for group in q.values()]
            near(within_corr(counts),expected['within_question'])
            near(within_corr(dens),expected['within_per_1k'])
            near(within_corr(early),expected['within_1024'])


    grouped = defaultdict(list)
    for row in unpack('cue-boundary-fixed.json.gz'):
        for label, bin_ in row['bins'].items():
            grouped[row['model'], row['arm'], label].append(bin_)
    for (model, arm, label), bins in grouped.items():
        usable = [b for b in bins if b['n']]
        expected = report['dev_fixed'][model]['bins'][label][arm]
        near(np.mean([100*b['sum'][1]/b['n'] for b in usable]), expected['mean'])
        assert sum(b['n'] for b in usable) == expected['rows'] and len(usable) == expected['questions']
    attention = unpack('cue-boundary-attention.json.gz')
    for m in ('ds7','q8'):
        full = attention[m+'.four_conditions']['rows']
        control = attention[m+'.transient']['rows']
        assert len(full)==len(control)==53
        read_diff=[]
        persistence=[]
        for orig,transient in zip(full,control):
            assert orig['key']==transient['key'] and orig['logical']==transient['logical']
            ix={q:i for i,q in enumerate(orig['logical'])}
            triples=np.asarray([[ix[t],ix[l],ix[r]] for _,t,l,r in orig['triplets']])
            weights=np.asarray(orig['arms']['B']['read'])[:,:,0].mean(axis=0)*100
            read_diff.append(weights[triples[:,0]].mean()-weights[triples[:,1:]].mean())
            D=np.asarray(orig['arms']['D']['mass'])
            H=np.asarray(transient['arms']['H']['mass'])
            assert D[ix[orig['j']]] == H[ix[orig['j']]]
            persistence.append(100*np.mean((D-H)[triples[:,0]]))
        near(np.mean(read_diff),report['attention'][m]['groups']['boundary']['B.original_read.contrast']['mean'])
        near(np.mean(persistence),report['one_read'][m]['boundary']['persistent_minus_transient_boundary_pp']['mean'])
    if 'five_positions' in report:
        five=unpack('cue-boundary-five.json.gz')
        for model, study in five.items():
            assert len(study['records'])==41
            for arm in ('B','C','F','D'):
                per_question=[]
                for r in study['records']:
                    mask=np.isin(r['classes'],[1,2])
                    v=np.asarray(r['arms'][arm]['mass'])
                    assert v.shape==mask.shape and mask.any()
                    per_question.append(np.mean(v[mask]))
                near(100*np.mean(per_question),report['five_positions'][model]['statistics'][arm+'.next_cue.boundary']['mean'])
    if 'matched_banks' in report:
        old_bank=unpack('cue-boundary-matched-bank.json.gz')
        five=unpack('cue-boundary-five.json.gz')
        for model, study in old_bank.items():
            g_means=[]
            d_means=[]
            for ref,old in zip(five[model]['records'],study['records']):
                for field in ('key','events','triplets','classes','logical'):
                    assert ref[field]==old[field]
                boundary=np.isin(ref['classes'],[1,2])
                g_means.append(100*np.asarray(old['arms']['G']['mass'])[boundary].mean())
                d_means.append(100*np.asarray(ref['arms']['D']['mass'])[boundary].mean())
            expected=report['matched_banks'][model]['boundary']
            near(np.mean(g_means),expected['means']['G'])
            near(np.mean(np.subtract(d_means,g_means)),expected['D_minus_G']['mean'])
    message = (f"Verified {len(draws['cells'])} free-generation conditions, "
               f"{len(grouped)} fixed-suffix summaries and 106 one-read controls.")
    print(message)
    if 'five_positions' in report:
        print("Verified all 82 five-event reference traces across both checkpoints.")
    if 'matched_banks' in report:
        print("Verified the legacy and predecessor-profiled banks on the same 82 traces.")

if __name__ == '__main__':
    check()
