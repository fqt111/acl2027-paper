"""Import complete predecessor-profile or ReBalance adaptation results from the paired ledgers."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
MODELS = {'ds15': 'R1-1.5B', 'ds7': 'R1-7B', 'q8': 'Qwen3-8B', 'qwq32': 'QwQ-32B'}
TASKS = {'aime24': ('AIME24', 240), 'aime25': ('AIME25', 240), 'amc': ('AMC23', 320),
         'math500': ('MATH500', 4000), 'gpqa': ('GPQA-D', 1584)}


def load(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def estimates(correct, tokens, base_correct, base_tokens, n):
    return 100 * (correct - base_correct) / n, 100 * (1 - tokens / base_tokens)


def verify_inputs(folder, kind, cell, saved, digest, roster, old):
    model, task, _ = cell.split('.')
    pair_file = folder / 'PAIR_SOURCES' / model / kind / (task + '.json.gz')
    packed = pair_file.read_bytes()
    if sha(packed) != digest:
        raise ValueError(f'{cell}: pair manifest changed')
    records = json.loads(gzip.decompress(packed))['records']
    pair = {(r[0], r[1]): r for r in records}
    expected = TASKS[task][1]
    assert len(records) == len(pair) == expected == saved['n'] == saved['baseline']['n']
    assert all(len(r) == (10 if kind == 'D' else 8) for r in records)
    assert {s for q, s in pair} == set(roster)
    assert len({q for q, s in pair}) * 8 == expected
    arms = {}
    for rel, raw_sha in saved['sources'].items():
        path = folder / rel
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
        raw = gzip.decompress(path.read_bytes())
        assert sha(raw) == raw_sha
        dst = arms.setdefault(path.parent.name, {})
        entries = json.loads(raw)
        assert entries['plan_sha'] == sha((path.parent.parent / 'PLAN.json').read_bytes())
        for r in entries['rows']:
            uid = (r[0], r[1])
            assert uid not in dst and uid in pair
            source = pair[uid]
            idx = 4 if path.parent.name == 'B' else 6
            assert r[9:11] == source[idx:idx+2]
            assert r[3] == source[2 if path.parent.name == 'B' else 3]
            dst[uid] = r
    treatment = 'D' if kind == 'D' else 'RB'
    assert set(arms) == ({'D'} if kind == 'D' else {'B', 'RB'})
    for arm, rows in arms.items():
        assert set(rows) == set(pair)
        metric = saved['baseline'] if arm == 'B' else saved
        assert (metric['correct'], metric['total_tokens'], metric['caps']) == (
            sum(bool(r[5]) for r in rows.values()), sum(r[4] for r in rows.values()), sum(bool(r[6]) for r in rows.values()))
        if kind == 'RB18':
            assert all(p[2] == p[3] for p in records)
            assert [sum(bool(r[j]) for r in rows.values()) for j in (7, 8)] == [saved['tails'][arm][k] for k in ('strict', 'broad')]
    base = saved['baseline']
    if treatment == 'D':
        assert all(base[k] == old['B'][k] for k in ('n', 'correct', 'total_tokens'))
        assert saved['original_G']['correct'] == old['G']['correct']
        assert math.isclose(saved['original_G']['mean'], old['G']['total_tokens'] / expected)
    delta, comp = estimates(saved['correct'], saved['total_tokens'], base['correct'], base['total_tokens'], expected)
    assert math.isclose(delta, saved['delta_pp'], abs_tol=1e-9) and math.isclose(comp, saved['compression'], abs_tol=1e-9)
    assert saved['pass_both'] == (100 * (saved['correct'] - base['correct']) >= -2 * expected and
                                  100 * (base['total_tokens'] - saved['total_tokens']) >= 15 * base['total_tokens'])


def publish(kind, folder):
    marker = folder / (kind + '_ACCEPTED.json')
    final = load(marker)
    control = load(PAPER / 'data/benchmark.json')
    protocol = load(folder / 'PROTOCOL.json')
    assert final['protocol_sha'] == sha((folder / 'PROTOCOL.json').read_bytes())
    assert final['control_sha'] == protocol['base_sha'] == control['active_control_table_sha256']
    models = list(MODELS) if kind == 'D' else ['q8']
    keys = [f'{m}.{t}.{kind}' for m in models for t in TASKS]
    assert set(final['cells']) == set(final['pair_sources']) == set(keys)
    data = {}
    for k in keys:
        model, task, _ = k.split('.')
        row = final['cells'][k]
        old = control['rows'][model + '.' + task]
        fresh = model in ('ds7', 'q8') and task == 'aime25'
        seeds = protocol['aime25_replacements' if fresh else 'original_18_seeds']
        verify_inputs(folder, kind, k, row, final['pair_sources'][k], seeds, old)
        data[k] = {key: value for key, value in row.items() if key != 'sources'}
    assert sum(r['n'] for r in data.values()) == final['n'] == (25536 if kind == 'D' else 6384)
    assert final['new_outputs'] == (25536 if kind == 'D' else 12768)
    slug = 'precache-results' if kind == 'D' else 'rebalance8-repair'
    product = dict(study=kind, receipt_sha256=sha(marker.read_bytes()), control_sha256=final['control_sha'],
                   pair_source_sha256=final['pair_sources'], profile_sha256=final['profile_sha'], cells=data)
    (PAPER / 'data' / (slug + '.json')).write_text(json.dumps(product, indent=2, sort_keys=True) + '\n')
    if kind == 'D':
        lines = [r'\begin{table*}[t]\centering\normalsize', r'\begin{tabular}{llrrrr}\toprule',
                 r'Checkpoint & Task & \multicolumn{2}{c}{Cue profile (G)} & \multicolumn{2}{c}{Predecessor profile (D)}\\',
                 r' & & $\Delta$ Acc. & Compression & $\Delta$ Acc. & Compression\\\midrule']
        for k, r in data.items():
            m, t, _ = k.split('.')
            g = r['original_G']
            lines.append(f"{MODELS[m]} & {TASKS[t][0]} & {g['delta_pp']:+.2f} & {g['compression']:.2f} & {r['delta_pp']:+.2f} & {r['compression']:.2f}" + r'\\')
        passed = sum(r['pass_both'] for r in data.values())
        lines += [r'\bottomrule\end{tabular}', r'\caption{Profiling the cue versus the preceding cache entry. Both variants write to the predecessor after cue selection. Accuracy changes (points) and compression (percent) use the same paired baseline. The predecessor profile meets both operating targets in ' + str(passed) + r' of 20 settings.}\label{tab:precache}\end{table*}']
        (PAPER / 'tables/precache-results.tex').write_text('\n'.join(lines) + '\n')
    else:
        note = PAPER / 'PRECACHE20_AND_RB_REPAIR.md'
        split = '\n## 修复版五任务结果\n'
        lines = ['','每格对照和干预均使用相同的 1.18 重复惩罚。周期复读统计末 128 个有效 token，检查周期 1 至 32。',
                 '', '| 任务 | 配对数 | 正确数 B → RB | 完整 token 均值 B → RB | 压缩率 | 准确率变化 pp | 严格周期 B → RB |',
                 '|---|---:|---:|---:|---:|---:|---:|']
        for k, r in data.items():
            t = k.split('.')[1]; b = r['baseline']; tails = r['tails']
            lines.append(f"| {TASKS[t][0]} | {r['n']} | {b['correct']} → {r['correct']} | {b['mean']:.1f} → {r['mean']:.1f} | {r['compression']:.2f}% | {r['delta_pp']:+.2f} | {tails['B']['strict']} → {tails['RB']['strict']} |")
        old = load(PAPER / 'data/rebalance8_original.json')['cells']
        lines.extend(['', '| 全部五任务 | 每臂数 | 正确数 B → RB | 压缩率 | 准确率变化 pp | 严格周期 B → RB | 触顶 B → RB |',
                      '|---|---:|---:|---:|---:|---:|---:|'])
        for name, pairs in [
            ('原设置', [(old[t + '.B'], old[t + '.RB']) for t in TASKS]),
            ('联合修复', [(dict(n=r['n'], tokens=r['baseline']['total_tokens'], correct=r['baseline']['correct'],
                             strict=r['tails']['B']['strict'], cap=r['baseline']['caps']),
                        dict(n=r['n'], tokens=r['total_tokens'], correct=r['correct'],
                             strict=r['tails']['RB']['strict'], cap=r['caps'])) for r in data.values()])]:
            totals = [{field: sum(pair[i][field] for pair in pairs) for field in ('n', 'tokens', 'correct', 'strict', 'cap')}
                      for i in (0, 1)]
            b, v = totals
            assert b['n'] == v['n'] == 6384
            delta, comp = estimates(v['correct'], v['tokens'], b['correct'], b['tokens'], b['n'])
            lines.append(f"| {name} | 6,384 | {b['correct']} → {v['correct']} | {comp:.2f}% | {delta:+.2f} | {b['strict']} → {v['strict']} | {b['cap']} → {v['cap']} |")
        note.write_text(note.read_text().split(split)[0].rstrip() + '\n' + split + '\n'.join(lines) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('kind', choices=('D', 'RB18'))
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    publish(args.kind, args.folder)
