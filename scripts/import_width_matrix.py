"""Validate the two-draw D2–D5 matrix and render its twenty-setting appendix.

Run with a final results JSON to import it. Run without arguments to rebuild
the LaTeX table entirely from the retained paper data.
"""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

from results_table import MODELS, TASKS, write


PAPER = Path(__file__).resolve().parents[1]
WIDTHS = (2, 3, 4, 5)
ARMS = {f"D{k}" for k in WIDTHS}
SIZES = {f"{model}.{task}": n for model, _ in MODELS for task, _, n in TASKS}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def no_duplicate_keys(pairs):
    mapping = {}
    for key, value in pairs:
        require(key not in mapping, f"Duplicate JSON key {key!r}")
        mapping[key] = value
    return mapping


def rates(row):
    delta = Fraction(100 * (row["correct"] - row["baseline_correct"]), row["n"])
    compression = Fraction(100 * (row["baseline_tokens"] - row["total_tokens"]),
                           row["baseline_tokens"])
    return delta, compression


def verify_row(row, size, context):
    fields = ("n", "correct", "baseline_correct", "total_tokens", "baseline_tokens")
    required = {*fields, "delta_pp", "compression", "pass_both"}
    require(isinstance(row, dict) and required <= row.keys(), f"{context}: incomplete row")
    require(all(type(row[k]) is int for k in fields), f"{context}: counts must be integers")
    require(row["n"] == size, f"{context}: expected {size} samples")
    require(all(0 <= row[k] <= size for k in ("correct", "baseline_correct")),
            f"{context}: correct counts exceed sample bounds")
    require(all(0 < row[k] <= 32768 * size for k in ("total_tokens", "baseline_tokens")),
            f"{context}: token totals exceed the run bounds")
    da, comp = rates(row)
    for field, exact in (("delta_pp", da), ("compression", comp)):
        value = row[field]
        require(type(value) in (float, int) and math.isfinite(value)
                and math.isclose(value, float(exact), rel_tol=0.0, abs_tol=1e-9),
                f"{context}: {field} disagrees with the counts")
    require(row["pass_both"] is (da >= -2 and comp >= 15),
            f"{context}: pass_both disagrees with the inclusive thresholds")


def select_draw(rows):
    # Equal sample sizes make the method correct count the accuracy ranking.
    return max((1, 2), key=lambda draw: (rows[draw-1]["correct"],
                                         rates(rows[draw-1])[1], -draw))


def width_rank(width, selected_rows):
    cell_rates = [rates(r) for r in selected_rows]
    wins = sum(d >= -2 and c >= 15 for d, c in cell_rates)
    shortfall = sum(max(0, -2-d) for d, c in cell_rates) / Fraction(len(cell_rates))
    mean_compression = sum(c for d, c in cell_rates) / len(cell_rates)
    return wins, -shortfall, mean_compression, -width


def verify(data):
    require(isinstance(data, dict) and isinstance(data.get("cells"), dict),
            "Expected a cells object")
    require(set(data["cells"]) == set(SIZES), "Expected all 20 checkpoint/task settings")
    require(type(data.get("winner")) is int and data["winner"] in WIDTHS,
            "Expected a single integer winner in 2..5")
    chosen = {k: [] for k in WIDTHS}
    for cell, size in SIZES.items():
        item = data["cells"][cell]
        require(isinstance(item, dict), f"{cell}: expected an object")
        rounds, selections = item.get("rounds"), item.get("selected_round")
        require(isinstance(rounds, dict) and set(rounds) == ARMS, f"{cell}: expected D2–D5")
        require(isinstance(selections, dict) and set(selections) == ARMS,
                f"{cell}: a round choice is required for every width")
        baselines = [set(), set()]
        for width in WIDTHS:
            arm = f"D{width}"
            rows = rounds[arm]
            require(isinstance(rows, list) and len(rows) == 2,
                    f"{cell}/{arm}: expected two complete rounds")
            for draw, row in enumerate(rows, start=1):
                verify_row(row, size, f"{cell}/{arm}/R{draw}")
                baselines[draw-1].add((row["baseline_correct"], row["baseline_tokens"]))
            selected = selections[arm]
            require(type(selected) is int and selected == select_draw(rows),
                    f"{cell}/{arm}: incorrect whole-round selection")
            chosen[width].append(rows[selected-1])
        for draw, observed in enumerate(baselines, start=1):
            require(len(observed) == 1, f"{cell}/R{draw}: baseline counts differ across widths")
    rank = {k: width_rank(k, chosen[k]) for k in WIDTHS}
    require(data["winner"] == max(WIDTHS, key=rank.get), "Winner disagrees with the 20-cell rank")
    return rank


def render(data, rank):
    lines = [r"\begin{table*}[t]\centering\small\setlength{\tabcolsep}{4pt}",
             r"\begin{tabular}{@{}llrrrrrrrr@{}}\toprule"]
    header = ["", ""] + [r"\multicolumn{2}{c}{D" + str(k) + "}" for k in WIDTHS]
    lines += [" & ".join(header) + r"\\",
              r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}\cmidrule(l){9-10}",
              " & ".join(["Checkpoint", "Task"] + [r"$\Delta A$", r"$C$"]*4) + r"\\\midrule"]
    for mi, (model, model_name) in enumerate(MODELS):
        if mi:
            lines.append(r"\addlinespace[3pt]")
        for ti, (task, task_name, _) in enumerate(TASKS):
            item = data["cells"][f"{model}.{task}"]
            columns = [model_name if ti == 0 else "", task_name]
            for width in WIDTHS:
                arm = f"D{width}"
                draw = item["selected_round"][arm]
                delta, compression = rates(item["rounds"][arm][draw-1])
                star = r"^{*}" if draw == 2 else ""
                columns += [f"${float(delta):+.2f}$", f"${float(compression):.2f}{star}$"]
            lines.append(" & ".join(columns) + r"\\")
    lines.append(r"\midrule")
    for draw, name in [(1, "Round 1 cell means"), (2, "Round 2 cell means"), (None, "Selected cell means")]:
        columns = [r"\multicolumn{2}{l}{" + name + "}"]
        for width in WIDTHS:
            arm = f"D{width}"
            rows = []
            for item in data["cells"].values():
                take = draw if draw is not None else item["selected_round"][arm]
                rows.append(rates(item["rounds"][arm][take-1]))
            mean_delta, mean_comp = (sum(column) / len(rows) for column in zip(*rows))
            columns += [f"${float(mean_delta):+.2f}$", f"${float(mean_comp):.2f}$"]
        lines.append(" & ".join(columns) + r"\\")
    counts = [r"\multicolumn{2}{c}{" + str(rank[k][0]) + "/20}" for k in WIDTHS]
    lines.append(" & ".join([r"\multicolumn{2}{l}{Settings meeting both targets}", *counts]) + r"\\")
    lines += [r"\bottomrule\end{tabular}",
              r"\caption{Trigger width across twenty settings. Each width uses the same ranked list of cue IDs. "
              r"$\Delta A$ is the accuracy change in percentage points and $C$ is token compression in percent. "
              r"Both numbers for each width come from one paired eight-sample-per-question round. "
              r"A star on $C$ identifies round 2 for the pair. Unmarked pairs use round 1. "
              r"We choose the round with more correct edited answers, breaking ties by higher paired compression and then round 1. "
              r"The three mean rows weight all settings equally. The last row counts selected settings with $\Delta A\geq -2$ and $C\geq 15$. "
              + f"D{data['winner']} ranks first across all twenty settings."
              + r"}\label{tab:width-matrix}\end{table*}"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, help="validated run's final JSON file")
    args = parser.parse_args()
    archived = PAPER / "data/width-matrix.json"
    source = args.source or archived
    if not source.is_file():
        parser.error(f"{source} is missing; supply the final results JSON for the first import")
    try:
        raw = source.read_text()
        data = json.loads(raw, object_pairs_hook=no_duplicate_keys)
        rank = verify(data)
        latex = render(data, rank)
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    # Retain the original result text, including optional hashes, per-round
    # counts and the common-seed first round. Rebuilds never modify that data.
    if args.source:
        write(archived, raw)
    write(PAPER / "tables/width-matrix.tex", latex)


if __name__ == "__main__":
    main()
