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

def check():
    report = json.loads((DATA / 'cue-boundaries.json').read_text())
    sources = json.loads((DATA / 'cue-boundary-sources.json').read_text())
    for name, digest in sources['export_sha'].items():
        assert hashlib.sha256((DATA/name).read_bytes()).hexdigest() == digest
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
    print(f"Verified {len(draws['cells'])} free-generation conditions and {len(grouped)} fixed-suffix summaries.")

if __name__ == '__main__':
    check()
