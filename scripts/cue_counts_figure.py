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
MODELS = (("ds15", "DeepSeek-R1-Distill 1.5B"), ("ds7", "DeepSeek-R1-Distill 7B"),
          ("q8", "Qwen3-8B"), ("qwq32", "QwQ-32B"))


def load_draws():
    """Each item is (seed, thinking cue count, complete length, thinking length, prefix cues)."""
    data = ROOT / "data"
    with gzip.open(data / "cue-boundary-draws.json.gz", "rt") as file:
        historical = json.load(file)
    groups = defaultdict(lambda: defaultdict(list))
    for model in ("ds7", "q8"):
        for task in ("math500", "aime24"):
            for values in historical["cells"][f"full.{model}.{task}.B"]:
                row = dict(zip(historical["columns"], values))
                groups[model, task][row["question_digest"]].append((
                    row["seed"], sum(row["cue_counts"]), row["all_generated_tokens"],
                    sum(row["prediction_opportunities"]), row["cues_in_first_1024_thinking_tokens"]
                ))
    for name in ("cue-count-additional-baselines.json.gz", "cue-count-ds15-qwq32-baselines.json.gz"):
        with gzip.open(data / name, "rt") as file:
            extra = json.load(file)
        for values in extra["rows"]:
            row = dict(zip(extra["columns"], values))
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
        ("math500", "MATH500", 500, [0, 5, 10]),
        ("gpqa", "GPQA-Diamond", 198, [0, 10, 20]),
        ("aime24", "AIME24", 30, [0, 10, 20, 30]),
        ("aime25", "AIME25", 30, [0, 10, 20, 30]),
    ]
    # Color, dash pattern, and marker jointly identify a model at print size.
    styles = {
        "ds15": ("#35669a", "D", (0, (4, 1.5, 1, 1.5)), "white"),
        "ds7": ("#00766d", "o", "-", "#00766d"),
        "q8": ("#af4e1e", "s", (0, (4, 1.8)), "white"),
        "qwq32": ("#76457d", "^", (0, (1, 1.3)), "#76457d"),
    }
    ranks = np.arange(1, 9)
    fig, axes = plt.subplots(1, 4, figsize=(6.32, 1.59), sharex=True)
    fig.subplots_adjust(left=.082, right=.99, bottom=.245, top=.69, wspace=.32)

    for ax, (task, title, n, ticks) in zip(axes.flat, panels):
        for model, label in MODELS:
            color, marker, line, fill = styles[model]
            lengths = lengths_by_rank(draws[model, task])
            assert lengths.shape == (n, 8)
            means = lengths.mean(axis=0) / 1000
            assert max(means) <= ticks[-1]
            ax.plot(ranks, means, color=color, linestyle=line, linewidth=1.14,
                    marker=marker, markersize=2.6, markerfacecolor=fill,
                    markeredgewidth=.72, label=label, zorder=3)
            ax.plot(8, means[-1], marker=marker, markersize=3.25, linestyle="none",
                    markerfacecolor=fill, markeredgecolor=color, markeredgewidth=.8,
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
    for model, label in MODELS:
        color, marker, line, fill = styles[model]
        handles.append(Line2D([], [], color=color, linestyle=line, linewidth=1.4,
                              marker=marker, markersize=3.4, markeredgewidth=.8,
                              markerfacecolor=fill, label=label))
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.535, 1.04),
               ncol=4, frameon=False, fontsize=9.2, handlelength=2.0,
               handletextpad=.45, columnspacing=1.55)
    fig.text(.014, .48, "Generated tokens (thousands)", ha="center",
             va="center", rotation=90, fontsize=9)
    fig.text(.535, .04, "Cue-count rank within each problem",
             ha="center", va="center", fontsize=9.1)
    fig.savefig(ROOT / "figures/cue-count-length.pdf",
                metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(ROOT / "figures/cue-count-length.png", dpi=240, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    render()
