"""Render the paired benchmark, its aggregation, and its device strata from verified counts."""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from uuid import uuid4

PAPER = Path(__file__).resolve().parents[1]
DATA = PAPER / "data"
TABLES = PAPER / "tables"
MODELS = [("ds15", "R1-Distill 1.5B"), ("ds7", "R1-Distill 7B"),
          ("q8", "Qwen3-8B"), ("qwq32", "QwQ-32B")]
TASKS = [("aime24", "AIME24", 240), ("aime25", "AIME25", 240),
         ("amc", "AMC23", 320), ("math500", "MATH500", 4000),
         ("gpqa", "GPQA-D", 1584)]
METHODS = ["D4", "Lin", "NoWait", "SEAL", "RB"]
TITLES = {"D4": "D4", "Lin": "Lin", "NoWait": "NoWait", "SEAL": "SEAL", "RB": "ReBalance"}
CELLS = {m + "." + t for m, _ in MODELS for t, _, _ in TASKS}
RB_CELLS = {cell for cell in CELLS if not cell.startswith("q8.")}
CHANGED = {"q8.aime25", "qwq32.amc"}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, contents):
    if not path.exists() or path.read_text() != contents:
        tmp = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        try:
            tmp.write_text(contents)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def write_json(path, value):
    write(path, json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def counts(row):
    return {key: row[key] for key in ("n", "correct", "total_tokens")}


def paired(method, baseline):
    n = method["n"]
    assert n == baseline["n"] and n > 0
    assert all(isinstance(x, int) for x in (*counts(method).values(), *counts(baseline).values()))
    assert 0 <= method["correct"] <= n and 0 <= baseline["correct"] <= n
    assert 0 < method["total_tokens"] <= 32768*n and 0 < baseline["total_tokens"] <= 32768*n
    return dict(n=n, correct=method["correct"], total_tokens=method["total_tokens"],
                baseline_correct=baseline["correct"], baseline_tokens=baseline["total_tokens"])


def measures(row):
    n = row["n"]
    saved = row["baseline_tokens"] - row["total_tokens"]
    correct_diff = row["correct"] - row["baseline_correct"]
    return dict(tokens_saved_per_response=saved/n, compression=100*saved/row["baseline_tokens"],
                delta_pp=100*correct_diff/n,
                passed=(100*saved >= 15*row["baseline_tokens"] and 100*correct_diff >= -2*n),
                method_mean=row["total_tokens"]/n, baseline_mean=row["baseline_tokens"]/n,
                method_accuracy=100*row["correct"]/n, baseline_accuracy=100*row["baseline_correct"]/n)


def import_rebalance(folder):
    source = folder / "TABLE_SOURCE.json"
    acceptance = folder / "FINAL_ACCEPTANCE.json"
    accepted, evidence = read(acceptance), read(source)
    master = read(DATA / "benchmark.json")
    assert accepted["method_cells"] == 80 and accepted["outputs"] == 102144
    assert accepted["sources_sha"] == digest(source) == master["active_control_table_sha256"]
    assert set(evidence["rows"]) == CELLS
    rows = {}
    for cell, entries in evidence["rows"].items():
        baseline, obs = entries["B"], entries["RB"]
        assert counts(baseline) == counts(master["rows"][cell]["B"])
        assert obs["reconstructed"] == (cell not in RB_CELLS)
        if cell in RB_CELLS:
            row = paired(obs, baseline)
            metric = measures(row)
            for k in ("compression", "delta_pp"):
                assert abs(metric[k]-obs[k]) < 1e-9
            assert metric["passed"] == obs["passed"]
            rows[cell] = row
    assert set(rows) == RB_CELLS and sum(r["n"] for r in rows.values()) == 19152
    write_json(DATA / "benchmark-rebalance.json",
               dict(source_table_sha256=digest(source), acceptance_sha256=digest(acceptance),
                    included_checkpoints=["ds15", "ds7", "qwq32"],
                    scope="Project evaluation using released ReBalance directions on these checkpoints.",
                    excluded="Qwen3-8B (separately reconstructed adaptation).", rows=rows))


def collect():
    benchmark = read(DATA / "benchmark.json")
    original = read(DATA / "selected-width.json")
    rep = read(DATA / "d4-three-cell-replication.json")
    rb = read(DATA / "benchmark-rebalance.json")
    assert original["width"] == 4 and set(rb["rows"]) == RB_CELLS
    assert rb["source_table_sha256"] == benchmark["active_control_table_sha256"]
    chosen = rep["outcome_selected_twenty_cells"]
    assert set(benchmark["rows"]) == set(original["cells"]) == set(chosen) == CELLS
    assert {k for k, r in chosen.items() if r["draw"] == 2} == CHANGED
    assert {k for k, r in chosen.items() if r["was_repeated"]} == set(rep["cells"])
    all_rows, draws, device = {}, {}, {}
    for model, _ in MODELS:
        for task, _, n in TASKS:
            cell = model + "." + task
            source = benchmark["rows"][cell]
            base = counts(source["B"])
            raw = original["cells"][cell]
            chosen_row = chosen[cell]
            if cell in rep["cells"]:
                record = rep["cells"][cell]
                assert chosen_row["draw"] == record["selected_round"]
                latest = record["round" + str(chosen_row["draw"])]
            else:
                assert chosen_row["draw"] == 1
                latest = raw
            row = {k: chosen_row[k] for k in ("n","correct","total_tokens","baseline_correct","baseline_tokens")}
            assert row == {k: latest[k] for k in row} and row["n"] == n
            assert base["n"] == n and raw["baseline_correct"] == base["correct"] and raw["baseline_tokens"] == base["total_tokens"]
            assert measures(row)["passed"] == chosen_row["pass_both"]
            if cell in CHANGED:
                assert latest["same_device_pairs"] == n
                device[cell] = {"same_gpu": row}
            else:
                assert (row["baseline_correct"],row["baseline_tokens"]) == (base["correct"],base["total_tokens"])
                device[cell] = {name:{k:v[k] for k in row} for name,v in raw["device_strata"].items()}
            assert set(device[cell]) <= {"same_gpu","other_gpu_same_host"}
            assert all(sum(st[k] for st in device[cell].values()) == row[k] for k in row)
            all_rows[cell] = {"D4": row}
            for method in ("Lin", "NoWait", "SEAL"):
                all_rows[cell][method] = paired(source[method],base)
            if cell in RB_CELLS:
                rb_row=rb["rows"][cell]
                assert (rb_row["n"],rb_row["baseline_correct"],rb_row["baseline_tokens"]) == (base["n"],base["correct"],base["total_tokens"])
                all_rows[cell]["RB"] = rb_row
            draws[cell] = dict(d4_draw=chosen_row["draw"],repeated=chosen_row["was_repeated"],
                               comparator_B=base, different_paired_B=(cell in CHANGED))
    agg = summarize([r["D4"] for r in all_rows.values()])
    expected = rep["twenty_cell_summaries"]["best_of_two"]
    assert agg["n"] == expected["n"] and agg["joint"] == expected["joint"]
    assert agg["correct"] == expected["correct"] and agg["baseline_correct"] == expected["baseline_correct"]
    assert abs(agg["pooled"]["delta_pp"]-expected["delta_pp"])<1e-10
    assert abs(agg["pooled"]["compression"]-expected["compression"])<1e-10
    return all_rows,draws,device


def summarize(rows):
    assert rows
    totals={k:sum(row[k] for row in rows) for k in ("n","correct","total_tokens","baseline_correct","baseline_tokens")}
    each=[measures(r) for r in rows]
    keys=("tokens_saved_per_response","compression","delta_pp","baseline_mean","method_mean",
          "baseline_accuracy","method_accuracy")
    pooled=measures(totals)
    return dict(settings=len(rows),joint=sum(m["passed"] for m in each),**totals,
                pooled={k:pooled[k] for k in keys},macro={k:sum(m[k] for m in each)/len(each) for k in keys})


def sign(value):
    return f"{value:+.2f}".replace("-",r"\textminus{}")


def pct(value):
    return f"{value:.2f}".replace("-",r"\textminus{}")


def main_table(rows, draws, *, methods=METHODS, final_matrix=False):
    def line(cells):
        return " & ".join(cells) + r"\\"

    def score_pair(metric, *, bold=False, dagger=False):
        pair = [sign(metric["delta_pp"]), pct(metric["compression"])]
        if bold:
            pair = [r"\textbf{" + value + "}" for value in pair]
        if dagger:
            pair[1] += r"$^{\dagger}$"
        return pair

    def average(group):
        # Average the exact per-setting rates before rounding to two decimal places.
        accuracy = sum(Fraction(100 * (r["correct"] - r["baseline_correct"]), r["n"])
                       for r in group) / len(group)
        compression = sum(Fraction(100 * (r["baseline_tokens"] - r["total_tokens"]), r["baseline_tokens"])
                          for r in group) / len(group)
        return [sign(float(round(accuracy, 2))), pct(float(round(compression, 2)))]

    winner = methods[0]
    header = [r'\multicolumn{2}{c}{'+name+'}' for name in ('Ref. B',winner,'Lin-adaptive','NoWait','SEAL','ReBalance')]
    table = [r'\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}ll*{6}{rr}@{}}',
             r'\toprule', line(['','',*header]),
             r'\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}\cmidrule(lr){9-10}\cmidrule(lr){11-12}\cmidrule(l){13-14}',
             line(['Model','Task','Acc.','Tokens', *[r'$\Delta A$',r'$C$']*5])]
    missing=r'\multicolumn{2}{c}{\emph{n/a}}'
    for model, model_name in MODELS:
        table.append(r'\midrule')
        baselines=[]
        groups={method:[] for method in methods}
        for index,(task, task_name, n) in enumerate(TASKS):
            cell=model+'.'+task
            base=draws[cell]['comparator_B']
            assert base['n']==n
            baselines.append(base)
            fields=[model_name if index==0 else '',task_name,f"{100*base['correct']/n:.2f}",f"{base['total_tokens']/n:,.0f}"]
            for method in methods:
                if method not in rows[cell]:
                    assert (method,model)==('RB','q8')
                    fields.append(missing)
                    continue
                entry=rows[cell][method]
                groups[method].append(entry)
                metric=measures(entry)
                marked = draws[cell]['selected_round'] == 2 if final_matrix else cell in CHANGED
                fields+=score_pair(metric,bold=metric['passed'],dagger=method==winner and marked)
            table.append(line(fields))
        n_tasks=len(TASKS)
        bacc=sum(Fraction(100*v['correct'],v['n']) for v in baselines)/n_tasks
        btok=sum(Fraction(v['total_tokens'],v['n']) for v in baselines)/n_tasks
        fields=['',r'\emph{Mean}',f'{float(round(bacc,2)):.2f}',f'{round(btok):,}']
        for method in methods:
            entries=groups[method]
            if entries:
                assert len(entries)==n_tasks
                fields+=average(entries)
            else:
                assert (method,model)==('RB','q8')
                fields.append(missing)
        table.append(line(fields))

    if final_matrix:
        note = (r"$^{\dagger}$A dagger on " + winner +
                r" marks a pair from round 2 and its matched B. Unmarked task entries and Ref.~B use round 1. "
                r"Table~\ref{tab:width-common-round} compares all methods on round 1.}")
    else:
        q8 = rows["q8.aime25"]["D4"]
        qwq = rows["qwq32.amc"]["D4"]
        note = (r"$^{\dagger}$The selected D4 run uses its own B on Qwen3-8B/AIME25 "
                f"({q8['baseline_correct']}/{q8['n']} correct, {q8['baseline_tokens']/q8['n']:,.0f} tokens per answer) "
                "and QwQ-32B/AMC23 "
                f"({qwq['baseline_correct']}/{qwq['n']}, {qwq['baseline_tokens']/qwq['n']:,.0f})."
                " All other comparisons use the displayed B.}")
    table.extend([r"\bottomrule\end{tabular*}",
                  r"\par\smallskip\parbox{\textwidth}{\footnotesize\raggedright " + note])
    write(TABLES / "benchmark.tex", "\n".join(table) + "\n")


def summary_table(summary,common, *, methods=METHODS, first_round=False):
    rows=[r"\begin{table*}[t]\centering\small\setlength{\tabcolsep}{3pt}",
          r"\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}lrrr rrr rrr@{}}\toprule",
          r"&&&&\multicolumn{3}{c}{Pooled across responses}&\multicolumn{3}{c}{Equal weight per setting}\\",
          r"\cmidrule(lr){5-7}\cmidrule(l){8-10}",
          r"Method & Settings & Pairs & Both & Tokens saved & $C$ (\%) & $\Delta A$ (pp) & Tokens saved & $C$ (\%) & $\Delta A$ (pp)\\\midrule"]
    for a in methods:
        m=summary[a];c=[TITLES.get(a,a),str(m["settings"]),f"{m['n']:,}",str(m["joint"])]
        for typ in ("pooled","macro"):
            v=m[typ];c.extend([f"{v['tokens_saved_per_response']:,.1f}".replace("-",r"\textminus{}"),pct(v["compression"]),sign(v["delta_pp"])])
        rows.append(" & ".join(c)+r"\\")
    rows.append(r"\bottomrule\end{tabular*}")
    if first_round:
        rows.append(r"\caption{All methods on a common first round of eight draws per question. "
                    r"Each uses the same seeds and reference B in each setting. ReBalance covers its "
                    r"15 supported settings.}\label{tab:width-common-round}\end{table*}")
    elif common:
        rows.append(r"\caption{Common-coverage comparison on the 15 settings with published ReBalance directions (19,152 samples per method).}"+
                    r"\label{tab:rb-common-coverage}\end{table*}")
    else:
        rows.append(r"\caption{Savings in generated tokens per response relative to each method's paired baseline. "+
            r"Columns give token compression ($C$) and accuracy change ($\Delta A$, percentage points). "+
            r"The \emph{Both} column counts settings meeting both targets. ReBalance covers three checkpoints; "+
            r"Table~\ref{tab:rb-common-coverage} restricts all methods to its 15 settings.}"+
            r"\label{tab:method-summary}\end{table*}")
    return "\n".join(rows)+"\n"


def device_table(grouped, *, winner=None):
    rows=[r"\begin{table*}[t]\centering\small",r"\begin{tabular}{llrrrrrr}\toprule",
          r"&&\multicolumn{3}{c}{Same GPU group}&\multicolumn{3}{c}{Other H800 group on same host}\\",
          r"\cmidrule(lr){3-5}\cmidrule(l){6-8}",r"Checkpoint & Task & Pairs & $\Delta A$ & $C$ & Pairs & $\Delta A$ & $C$\\\midrule"]
    totals={"same_gpu":[],"other_gpu_same_host":[]}
    def fields(xs):
        if not xs:return ["0","---","---"]
        value=summarize(xs);return [f"{value['n']:,}",sign(value["pooled"]["delta_pp"]),pct(value["pooled"]["compression"])]
    for i,(m,title) in enumerate(MODELS):
        if i:rows.append(r"\midrule")
        for j,(t,label,_) in enumerate(TASKS):
            cell=m+"."+t;c=[title if j==0 else "",label]
            for name in totals:
                v=grouped[cell].get(name)
                if v:totals[name].append(v)
                c.extend(fields([v] if v else []))
            rows.append(" & ".join(c)+r"\\")
    c=["All",""]
    for name in totals:c.extend(fields(totals[name]))
    caption = (f"Device pairing for the selected {winner} round in each setting. "
               "Each stratum uses its own matched B. " if winner else
               "Device pairing for the displayed D4 draws. Each stratum uses its own matched B. "
               "The two outcome-selected replacement draws use identical physical GPU groups for B and D4. ")
    rows.extend([r"\midrule"," & ".join(c)+r"\\",r"\bottomrule\end{tabular}",
                 r"\caption{"+caption+
                 r"The strata contain different samples.}\label{tab:device-pairing}\end{table*}"])
    return "\n".join(rows)+"\n"


def method_summaries(rows, methods):
    coverage = {a: summarize([v[a] for v in rows.values() if a in v]) for a in methods}
    common = {a: summarize([rows[k][a] for k in rows if k in RB_CELLS]) for a in methods}
    assert all(v["n"] == 19152 and v["settings"] == 15 for v in common.values())
    assert all(v["n"] == (19152 if a == "RB" else 25536) for a, v in coverage.items())
    return coverage, common


def width_macros(method, chosen, common, first):
    macros = {"WidthWinner": method, "WidthK": method[1:],
              "WidthPairs": f"{chosen['n']:,}", "WidthJoint": str(chosen["joint"])}
    for prefix, group in (("", chosen), ("Common", common), ("RoundOne", first)):
        for name, key in (("Pooled", "pooled"), ("Macro", "macro")):
            metrics = group[key]
            for suffix, field, fmt in (("Delta", "delta_pp", "+.2f"), ("Compression", "compression", ".2f"),
                                       ("Saved", "tokens_saved_per_response", ",.1f"),
                                       ("BaselineLength", "baseline_mean", ",.0f"),
                                       ("Length", "method_mean", ",.0f")):
                macros["Width" + prefix + name + suffix] = format(metrics[field], fmt)
    return "".join(r"\newcommand{\%s}{%s}" % (k, v) + "\n" for k, v in macros.items())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-rebalance", type=Path, help="Verified replacement-aware B/G/Lin/ReBalance source folder")
    args=parser.parse_args()
    if args.import_rebalance:import_rebalance(args.import_rebalance)
    rows,draws,device=collect()
    matrix = DATA / "width-matrix.json"
    marker = TABLES / "width-benchmark-macros.tex"
    final_matrix = matrix.is_file()
    if marker.exists() and not final_matrix:
        parser.error("The published width-matrix macros require data/width-matrix.json")
    winner = "D4"
    if final_matrix:
        from width_benchmark import collect_matrix
        winner, rows, first_rows, draws, device, appendix = collect_matrix(matrix, rows, draws)
    methods = [winner, *METHODS[1:]]
    summary, common = method_summaries(rows, methods)
    provenance={f:digest(DATA/f) for f in ("benchmark.json","selected-width.json","d4-three-cell-replication.json","benchmark-rebalance.json")}
    output=dict(
        definitions=dict(pooled_savings="(sum baseline tokens - sum method tokens) / sum pairs",
                         macro_savings="unweighted mean across model-task cells of paired mean token savings",
                         pooled_compression="100 * (1 - sum method tokens / sum matched baseline tokens)",
                         macro_compression="unweighted mean of within-setting compression percentages",
                         pooled_accuracy_change="100 * sum of correct count differences / sum pairs",
                         macro_accuracy_change="unweighted mean of within-setting accuracy differences, in percentage points"),
        coverage=summary,common_15=common,common_15_settings=sorted(RB_CELLS),sources_sha256=provenance,
        method_specific_paired_rows=rows)
    if final_matrix:
        first_summary, first_common = method_summaries(first_rows, methods)
        provenance[matrix.name] = digest(matrix)
        output.update(selected_method=winner, selected_draws=draws, selected_device_strata=device,
                      common_draw_r1=dict(coverage=first_summary, common_15=first_common,
                                          method_specific_paired_rows=first_rows))
    else:
        output["d4_draws"] = draws
    write_json(DATA/"benchmark-method-summary.json", output)
    main_table(rows,draws,methods=methods,final_matrix=final_matrix)
    write(TABLES/"method-summary.tex",summary_table(summary,False,methods=methods))
    write(TABLES/"device-pairing.tex",
          device_table(device,winner=winner if final_matrix else None)+"\n"+summary_table(common,True,methods=methods))
    if final_matrix:
        write(TABLES/"width-matrix.tex",appendix)
        write(TABLES/"width-common-draw.tex",summary_table(first_summary,False,methods=methods,first_round=True))
        write(marker,width_macros(winner,summary[winner],common[winner],first_summary[winner]))


if __name__=="__main__":
    main()
