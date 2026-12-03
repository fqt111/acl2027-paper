"""Figure 1. Mean response length at each of eight within-problem cue-count ranks."""
import gzip
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from figure_style import set_paper_type

ROOT = Path(__file__).resolve().parents[1]
TASKS = (("math500", "MATH500", 500), ("aime24", "AIME24", 30),
         ("aime25", "AIME25", 30), ("gpqa", "GPQA-D", 198))
MODELS = (("ds7", "DS7"), ("q8", "Q8"))


def load_draws():
    """Each item is (seed, thinking cue count, complete length, thinking length, prefix cues)."""
    data = ROOT / "data"
    with gzip.open(data / "cue-boundary-draws.json.gz", "rt") as file:
        historical = json.load(file)
    groups = defaultdict(lambda: defaultdict(list))
    for model, _ in MODELS:
        for task in ("math500", "aime24"):
            for values in historical["cells"][f"full.{model}.{task}.B"]:
                row = dict(zip(historical["columns"], values))
                groups[model, task][row["question_digest"]].append((
                    row["seed"], sum(row["cue_counts"]), row["all_generated_tokens"],
                    sum(row["prediction_opportunities"]), row["cues_in_first_1024_thinking_tokens"]
                ))
    with gzip.open(data / "cue-count-additional-baselines.json.gz", "rt") as file:
        additional = json.load(file)
    for values in additional["rows"]:
        row = dict(zip(additional["columns"], values))
        groups[row["model"], row["task"]][row["question_digest"]].append((
            row["seed"], row["cue_count"], row["generated_tokens"],
            row["thinking_tokens"], row["prefix_cues"]
        ))
    return groups


def lengths_by_rank(questions):
    """Return all eight complete lengths for each problem, averaging cue-count ties."""
    ranked = []
    for key in sorted(questions):
        draws = sorted(questions[key], key=lambda row: row[1])
        assert len(draws) == len({row[0] for row in draws}) == 8
        counts = np.asarray([row[1] for row in draws])
        lengths = np.asarray([row[2] for row in draws])
        ranked.append([lengths[counts == count].mean() for count in counts])
    return np.asarray(ranked)


def render():
    set_paper_type()
    draws = load_draws()
    # AIME years sit side by side and share a length scale.
    panels = [
        ("math500", "MATH500", 500, [0, 4, 8]),
        ("gpqa", "GPQA-Diamond", 198, [0, 8, 16]),
        ("aime24", "AIME24", 30, [0, 12, 24]),
        ("aime25", "AIME25", 30, [0, 12, 24]),
    ]
    models = [
        ("ds7", "DS7", "#086b72", "o", "-"),
        ("q8", "Qwen3-8B", "#a64d26", "s", (0, (3, 1.6))),
    ]
    ranks = np.arange(1, 9)
    fig, axes = plt.subplots(2, 2, figsize=(3.25, 2.56), sharex=True)
    fig.subplots_adjust(left=.153, right=.98, bottom=.17, top=.805,
                        wspace=.30, hspace=.60)

    for ax, (task, title, n, ticks) in zip(axes.flat, panels):
        for model, label, color, marker, line in models:
            lengths = lengths_by_rank(draws[model, task])
            assert lengths.shape == (n, 8)
            means = lengths.mean(axis=0) / 1000
            fill = color if model == "ds7" else "white"
            ax.plot(ranks, means, color=color, linestyle=line, linewidth=1.35,
                    marker=marker, markersize=2.65, markerfacecolor=fill,
                    markeredgewidth=.72, label=label, zorder=3)
            ax.plot(8, means[-1], marker=marker, markersize=3.7, linestyle="none",
                    markerfacecolor=fill, markeredgecolor=color, markeredgewidth=.95,
                    zorder=4)
        ax.set_title(title, loc="left", fontsize=10, fontweight="bold", pad=3)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#d9e1e1", linewidth=.55)
        ax.set_xlim(.78, 8.26)
        ax.set_ylim(0, ticks[-1] * 1.035)
        ax.set_xticks([1, 4, 8])
        ax.set_yticks(ticks)
        ax.tick_params(axis="x", labelsize=8.25, width=.5, length=2, pad=2)
        ax.tick_params(axis="y", labelsize=8.25, length=0, pad=3)
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.spines["bottom"].set_linewidth(.65)
        ax.spines["bottom"].set_color("#65777b")

    handles = []
    for model, label, color, marker, line in models:
        handles.append(Line2D([], [], color=color, linestyle=line, linewidth=1.4,
                              marker=marker, markersize=3.4, markeredgewidth=.8,
                              markerfacecolor=color if model == "ds7" else "white", label=label))
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.545, 1.01),
               ncol=2, frameon=False, fontsize=9.2, handlelength=2.0,
               handletextpad=.45, columnspacing=1.5)
    fig.text(.026, .49, "Generated tokens (thousands)", ha="center",
             va="center", rotation=90, fontsize=9)
    fig.text(.565, .045, "Cue-count rank within each problem",
             ha="center", va="center", fontsize=9.1)
    fig.savefig(ROOT / "figures/cue-count-length.pdf",
                metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(ROOT / "figures/cue-count-length.png", dpi=240, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    render()
