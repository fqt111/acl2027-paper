"""Draw the two development studies at their final ACL text width."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from figure_style import set_paper_type


ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 452, 184
INK = "#182b31"
MUTED = "#445960"
RULE = "#cbd4d3"
COLORS = {"DS7": "#167263", "Q8": "#bc9456"}
MODELS = ("DS7", "Q8")

# Natural and fixed-path estimates, respectively, from the two studies in
# H139_CONFIRM5_AND_PRETOKEN_BRIDGE_20261118/FINAL_REPORT. Within each
# pair the model order is DS7, Q8. A missing panel was not measured here.
ACTIONS = (
    ("Confirm before cue", (23.90, 12.86), (-0.78, 1.56), (10.70, 9.53)),
    ("Confirm before\nordinary token", (18.13, 15.13), (-6.25, 1.56), (6.14, 6.02)),
    ("Confirm after newline", (-7.30, 1.40), (-13.28, -2.34), (3.27, 5.98)),
    ("Insert factual sentence\nbefore cue", None, None, (2.64, 5.19)),
    ("Edit cached value of\ntoken before cue", None, None, (2.34, 2.76)),
)
ROW_Y = (124, 99, 74, 42, 16)
# The minimum and maximum leave space for direct labels outside the bars.
PANELS = (
    ("A", "Token savings (%)", 121, 222, -18, 34),
    ("B", "Accuracy change (pp)", 229, 332, -21, 7),
    ("C", "Cue mass reduction (%)", 341, 451, 0, 15.4),
)


def draw_figure():
    set_paper_type()
    fig = plt.figure(figsize=(WIDTH / 72, HEIGHT / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(0, HEIGHT))
    ax.axis("off")

    def label(x, y, text, size=9, **kwargs):
        ax.text(x, y, text, fontsize=size, color=kwargs.pop("color", INK),
                ha=kwargs.pop("ha", "left"), va="center", **kwargs)

    # Headers separate the sampling protocols. Reading a row across A and B
    # therefore compares cost and quality for the same free generations.
    label(1, 175, "Free generation", 12.1, fontweight="bold")
    label(1, 162, "64 development questions · up to five insertions", 9, color=MUTED)
    label(338, 175, "Five edits, same suffix", 11.5, fontweight="bold")
    label(338, 162, "53 development questions", 9, color=MUTED)
    for left, right in [(1, 332), (338, 451)]:
        ax.plot([left, right], [152, 152], color=MUTED, linewidth=0.65)

    label(1, 143, "Intervention", 9.2, fontweight="bold")
    label(89, 143, "Model", 9.2, fontweight="bold")
    for i, (name, *_) in enumerate(ACTIONS):
        y = ROW_Y[i]
        label(1, y, name, 9.3, linespacing=0.96)
        for model, dy in zip(MODELS, (5.3, -5.3)):
            label(89, y + dy, model, 8.4, color=MUTED)

    # A light divider separates the three placement conditions from the fixed-suffix probes.
    ax.plot([1, 451], [58, 58], linewidth=0.65, color=RULE)
    ax.plot([335, 335], [4, 150], linewidth=0.55, color=RULE)
    label(221, 30, "Evaluated on the fixed suffix only", 8.8,
          color=MUTED, ha="center", fontstyle="italic")
    for idx, (letter, title, left, right, low, high) in enumerate(PANELS):
        label(left, 143, f"{letter}  {title}", 9.4, fontweight="bold")
        scale = (right - left) / (high - low)
        zero = left - low * scale
        bottom = 7 if letter == "C" else 65
        ax.plot([zero, zero], [bottom, 132.5], color="#8a9998", linewidth=0.7)
        for y, action in zip(ROW_Y, ACTIONS):
            values = action[idx + 1]
            if values is None:
                continue
            for model, dy, value in zip(MODELS, (5.3, -5.3), values):
                tip = zero + value * scale
                ax.add_patch(Rectangle((min(zero, tip), y + dy - 2.7),
                                       abs(tip - zero), 5.4,
                                       color=COLORS[model], linewidth=0))
                number = (f"{value:+.2f}" if letter == "B" else f"{value:.2f}").replace("-", "−")
                dx = 2.0 if value >= 0 else -2.0
                align = "left" if value >= 0 else "right"
                label(tip + dx, y + dy, number, 8.4, ha=align)

    fig.savefig(ROOT / "figures" / "confirmation.pdf",
                metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    draw_figure()
