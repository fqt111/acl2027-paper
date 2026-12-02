"""Draw Figure 1 as one token sequence linked to a single edited cache entry."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.path import Path as Curve
from numpy import isclose

from figure_style import set_paper_type


ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data/figure1_overview.json").read_text())
trace = data["snippets"][0]
read = data["reference_read"]
selection = read["selection"]
assert read["teacher_input_sha"] == trace["teacher_input_sha256"]
assert selection["ordinal"] == trace["reference_ordinal"]
assert selection["cue"] == trace["cue_position_zero_based"] == selection["address"] + 1
assert trace["cue"] == "Wait" and trace["predecessor"] == "."
assert trace["continuation"].startswith(",")
assert [r["row"] for r in read["rows"]] == [selection["cue"], selection["cue"] + 1]
weights = [r["alpha"] for r in read["rows"]]
for row in read["rows"]:
    assert isclose(row["alpha"] + row["remaining"], 1)
    assert isclose(row["shift_norm"], row["alpha"] * read["delta_norm"], atol=1e-10, rtol=0)

set_paper_type()
plt.rcParams.update({"svg.hashsalt": "cue-position-read", "svg.fonttype": "none"})
WIDTH, HEIGHT = 466, 170
fig = plt.figure(figsize=(WIDTH / 72, HEIGHT / 72), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0), aspect="equal")
ax.axis("off")
INK, GRAY, HAIR = "#182d34", "#4c5d64", "#acb8b9"
TEAL, PALE = "#00685c", "#e4f1eb"
AMBER, HONEY = "#805010", "#fae9c4"


def text(x, y, words, size, color=INK, align="center", bold=False, italic=False, background=None):
    style = dict(fontweight="bold" if bold else "normal", fontstyle="italic" if italic else "normal")
    box = dict(facecolor=background, edgecolor="none", pad=0.9) if background else None
    ax.text(x, y, words, fontsize=size, ha=align, va="center", color=color, bbox=box, zorder=6, **style)


def line(points, color, width, dash=None):
    ax.plot(*zip(*points), color=color, linewidth=width, solid_capstyle="round",
            solid_joinstyle="round", linestyle=dash or "-", zorder=1)


def rounded(x, y, w, h, fill, edge="none", radius=4, width=0.7):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                               fc=fill, ec=edge, linewidth=width, zorder=2))


def arc(start, c1, c2, end, color, width=1.1, tip=8):
    path = Curve([start, c1, c2, end],
                 [Curve.MOVETO, Curve.CURVE4, Curve.CURVE4, Curve.CURVE4])
    ax.add_patch(FancyArrowPatch(path=path, arrowstyle="-|>", mutation_scale=tip,
                                 color=color, linewidth=width, zorder=3))


# One rail of visible tokens. A query endpoint sits below its own token and
# receives the value contribution there, after that token has been sampled.
period_x, wait_x, comma_x = 151, 268, 365
text(5, 12, "Generated tokens", 10.4, GRAY, "left", italic=True)
for x, words in [(period_x, "predecessor"), (wait_x, "sampled cue"), (comma_x, "next token")]:
    text(x, 12, words, 9.7, AMBER if x == wait_x else GRAY, bold=x == wait_x)
rail_y = 35
for start, end in [(102, 134), (169, 236), (300, 351), (378, 390)]:
    line([(start, rail_y+1), (end, rail_y+1)], HAIR, 0.75)
text(94, rail_y, trace["before"], 21.5, align="right")
rounded(period_x-12, rail_y-13, 24, 26, PALE, TEAL, 4)
text(period_x, rail_y-1.5, trace["predecessor"], 22, TEAL, bold=True)
rounded(wait_x-24, rail_y-13, 48, 26, HONEY, radius=4)
text(wait_x, rail_y, trace["cue"], 20, AMBER, bold=True)
text(comma_x, rail_y-1.2, ",", 22)
text(395, rail_y, "hold on …", 15.8, align="left")

# Distinguish the cache address (period), the trigger (Wait) and the attention
# read at the cue. Its query can affect the next prediction, never the cue draw.
line([(period_x, 50), (period_x, 89)], HAIR, 0.9, (0, (2, 2.3)))
text(105, 96, "Period’s cache", 11.7, INK, "left", bold=True)
for x in (wait_x, comma_x):
    line([(x, 51), (x, 64)], HAIR, 0.85)
    rounded(x-25, 64, 50, 16, "white", "#b1c5c1", 8)
    text(x, 72.2, "query read", 9.7)

# The amber trigger and the pair of teal reads use different endpoints.
arc((wait_x-12, 50), (244, 68), (207, 76), (191, 103), AMBER, 1.15, 8.5)
text(218, 76.5, "rotate", 10.3, AMBER, italic=True, background="white")
rounded(105, 105, 95, 39, "#f3f5f5", "#9aa9a9", 3)
rounded(147, 105, 54, 39, TEAL, radius=3)
text(126, 118, "K", 17.5, GRAY, italic=True)
text(174, 118, "V → V′", 15.3, "white", bold=True, italic=True)
text(126, 136, "fixed key", 9.4, GRAY)
text(174, 136, "edited value", 9.4, "white")

# Place the offline construction in the margin. It supplies the cue-specific
# direction to the write, and contains no second copy of the decode pipeline.
text(5, 91, "Direction for Wait", 11.3, INK, "left", bold=True)
text(5, 107, "Learn offline from", 9.8, GRAY, "left")
text(5, 119, "reference gradients at", 9.8, GRAY, "left")
text(5, 131, "the V before Wait.", 9.8, GRAY, "left")
arc((62, 139), (90, 166), (152, 169), (174, 146), "#738987", 0.9, 7.5)

# Only the width of the curved shaft encodes the measured attention mass.
# Small arrow tips keep both query-read endpoints visible at print size.
arc((202, 115), (225,115), (253,110), (wait_x,81.5), TEAL, 18*weights[0], 8.4)
arc((202, 124), (240,159), (343,143), (comma_x,81.5), TEAL, 18*weights[1], 8.4)
for x, weight in zip((wait_x, comma_x), weights):
    text(x + 4, 92, f"{weight:.2%}", 11.3, TEAL, "left", bold=True)
    text(x + 4, 103.5, "attention weight", 9.4, GRAY, "left")


stem = ROOT / "figures/method-framework"
fig.savefig(stem.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
fig.savefig(stem.with_suffix(".svg"), metadata={"Date": None})
svg = stem.with_suffix(".svg")
svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
