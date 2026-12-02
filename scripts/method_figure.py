"""Render the editable artwork for Figure 1 at the manuscript's print size."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from figure_style import set_paper_type


ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "data/figure1_overview.json").read_text())
set_paper_type()
plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "cue-cache-figure-1"})

WIDTH, HEIGHT = 468, 267
fig = plt.figure(figsize=(WIDTH / 72, HEIGHT / 72), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0), aspect="equal")
ax.axis("off")
INK, MUTED, GRID = "#1f3039", "#4a5c65", "#bbc6ca"
TEAL, MINT = "#006653", "#d9eee6"
AMBER, GOLD = "#795013", "#f9e2a6"
SLATE, FOG = "#556c7c", "#e7edf0"


def label(x, y, content, size=9.4, color=INK, align="left", bold=False, italic=False):
    ax.text(x, y, content, va="center", ha=align, fontsize=size, color=color,
            fontweight="bold" if bold else "normal", fontstyle="italic" if italic else "normal")


def box(x, y, w, h, face, edge="none", radius=2, lw=0.65):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                               facecolor=face, edgecolor=edge, linewidth=lw))


def line(points, color=GRID, width=0.65, dashed=False):
    ax.plot(*zip(*points), color=color, linewidth=width, solid_capstyle="round",
            solid_joinstyle="round", linestyle=(0, (2, 2)) if dashed else "-")


def arrow(start, end, color=MUTED, width=0.9, head=7):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", shrinkA=0, shrinkB=0,
                                 linewidth=width, color=color, mutation_scale=head))


def tag(x, y, w, h, content, face, color, size=9.5, bold=True, outline="none"):
    box(x, y, w, h, face, outline)
    label(x + w / 2, y + h / 2, content, size, color, "center", bold)


def heading(x, y, letter, title):
    tag(x, y, 15, 15, letter, INK, "white", 10.4)
    label(x + 21, y + 7.6, title, 12, bold=True)


def reference_panel():
    heading(3, 3, "A", "Learn a cue direction offline")
    label(4, 29, "Completed reference solutions", 10, bold=True)
    for row, fragment in enumerate(DATA["snippets"]):
        y = 42 + 17 * row
        label(76, y + 6, fragment["before"], 10, align="right")
        tag(79, y, 15, 12, fragment["predecessor"], MINT, TEAL, 11, outline=TEAL)
        tag(98, y, 32, 12, fragment["cue"], GOLD, AMBER)
        label(132, y + 6, fragment["continuation"], 9.9)
    # The backward arrow returns from fixed suffix predictions to the cache.
    line([(180, 73), (180, 80), (86.5, 80)], TEAL, 0.95)
    arrow((86.5, 80), (86.5, 72), TEAL, 0.95, 6.4)
    label(3, 91, "Gradient of the </think>–cue margin at the preceding V", 9.1)
    label(4, 112, "Average by question", 9.4, MUTED)
    arrow((84, 112), (102, 112), TEAL)
    tag(106, 103, 106, 18, "Direction for Wait", TEAL, "white", 10.1)


def write_panel():
    heading(234, 3, "B", "Edit after the cue is sampled")
    label(235, 29, "Generating", 10, bold=True)
    label(290, 29, "… 2", 10)
    tag(310, 21.5, 17, 15, ".", MINT, TEAL, 12, outline=TEAL)
    tag(332, 21.5, 33, 15, "Wait", GOLD, AMBER, 10)
    arrow((368, 29), (386, 29))
    label(390, 29, "next token?", 9.6, MUTED, italic=True)
    line([(318.5, 38), (318.5, 45), (300, 45)], TEAL, 0.8)
    arrow((300, 45), (300, 52), TEAL, 0.8, 6)
    line([(348.5, 38), (348.5, 45), (406, 45)], AMBER, 0.8)
    arrow((406, 45), (406, 53), AMBER, 0.8, 6)
    box(235, 55, 107, 65, "#f4f7f7", GRID, 3)
    label(288.5, 64, "Cache at the period", 9.8, INK, "center", True)
    line([(240, 73), (337, 73)])
    label(243, 83, "Key", 9.4)
    label(277, 83, "unchanged", 9.4, MUTED)
    label(243, 103, "Value", 9.4, TEAL, bold=True)
    label(277, 103, "rotated V′", 9.4, TEAL, bold=True)
    tag(347, 55, 115, 16, "Look up direction for Wait", MINT, TEAL, 9.4)
    arrow((406, 72.5), (406, 80), TEAL, 0.8, 6)
    # This angle only diagrams the norm-preserving rotation. The measured
    # head is high-dimensional; its observed displacement is shown in C.
    origin = (371, 105)
    radius = 25.5
    angle = 36
    ax.add_patch(Arc(origin, 2*radius, 2*radius, theta1=360-angle, theta2=360,
                     linewidth=0.75, color=SLATE))
    for degrees, color in [(0, SLATE), (angle, TEAL)]:
        radians = np.radians(degrees)
        endpoint = (origin[0] + radius*np.cos(radians), origin[1] - radius*np.sin(radians))
        arrow(origin, endpoint, color, 1.2)
    label(398, 106, "V", 9, SLATE, italic=True)
    label(392, 86, "V′", 9, TEAL, bold=True, italic=True)
    label(437, 104, "Same norm", 9.5, MUTED, "center")
    arrow((367, 103), (343.5, 103), TEAL, 0.95)


def attention_panel():
    heading(3, 132, "C", "Each query reads its own mixture of cached values")
    label(465, 140, "Fixed queries and keys from the first trace in A", 8.9, MUTED, "right", italic=True)
    label(6, 160, "Query", 10.2, bold=True)
    label(139, 160, "Match to cached keys", 10.2, INK, "center", True)
    label(281, 160, "Pool cached values", 10.2, INK, "center", True)
    label(417, 160, "Head read change ‖Δo‖", 9.8, INK, "center", True)
    label(139, 175, "Weight on the period’s key", 9.3, MUTED, "center")
    ax.add_patch(Rectangle((225, 172), 7, 7, fc=TEAL, ec="none"))
    label(235, 175.5, "Edited V′", 9.1, TEAL)
    ax.add_patch(Rectangle((279, 172), 7, 7, fc=FOG, ec=GRID, lw=0.5))
    label(289, 175.5, "Other values", 9.1, MUTED)
    ref = DATA["reference_read"]
    delta_norm = ref["delta_norm"]
    label(417, 175, f"‖ΔV‖ = {delta_norm:.3f}", 9.3, MUTED, "center")

    # Use the original reference row order. The bars display attention weights
    # in the pool; the head read changes by alpha times the value displacement.
    sel = ref["selection"]
    trace = DATA["snippets"][0]
    assert ref["teacher_input_sha"] == trace["teacher_input_sha256"]
    assert (sel["ordinal"], sel["cue"]) == (trace["reference_ordinal"], trace["cue_position_zero_based"])
    assert sel["address"] == sel["cue"] - 1
    assert [r["row"] for r in ref["rows"]] == [sel["cue"], sel["cue"] + 1]
    for i, (token, row) in enumerate(zip(["Wait", "Next comma"], ref["rows"])):
        y = 191 + 19*i
        share = row["alpha"]
        other = row["remaining"]
        assert np.isclose(share + other, 1)
        assert np.isclose(row["shift_norm"], share * delta_norm, rtol=0, atol=1e-10)
        label(6, y, token, 10.2, italic=(i == 0))
        arrow((64, y), (79, y))
        label(139, y, f"{share:.2%}", 11.4, TEAL, "center", True)
        arrow((193, y), (209, y))
        start, width = 215, 130
        ax.add_patch(Rectangle((start, y-5.7), width, 11.4, fc=FOG, ec="none"))
        ax.add_patch(Rectangle((start, y-5.7), share*width, 11.4, fc=TEAL, ec="none"))
        label(start + (1+share)*width/2, y, f"{other:.2%} other", 9.1, MUTED, "center")
        arrow((351, y), (370, y))
        label(417, y, f"{row['shift_norm']:.3f}", 11.4, TEAL, "center", True)

    # Both routes meet the residual at the pictured step. Neither arrow
    # asserts anything about downstream consequences of a direct residual edit.
    line([(4, 222), (464, 222)])
    label(5, 235, "Cache edit", 9.9, TEAL, bold=True)
    arrow((56, 235), (73, 235), TEAL)
    label(78, 235, "attention read", 9.5)
    arrow((141, 235), (157, 235))
    label(162, 235, "output projection", 9.5)
    arrow((239, 235), (258, 235))
    ax.add_patch(Circle((267, 235), 6.7, ec=MUTED, fc="white", lw=0.8))
    line([(264, 235), (270, 235)], INK, 0.9)
    line([(267, 232), (267, 238)], INK, 0.9)
    arrow((275, 235), (294, 235))
    label(300, 235, "residual stream at this step", 9.7, bold=True)
    label(5, 256, "Alternative direct residual write at the cue", 9.7, SLATE, bold=True)
    line([(185, 256), (267, 256)], SLATE, 0.95, dashed=True)
    arrow((267, 256), (267, 243), SLATE, 0.9)


reference_panel()
line([(225.5, 4), (225.5, 119)], width=0.7)
write_panel()
line([(3, 126), (464, 126)], width=0.8)
attention_panel()

out = ROOT / "figures/method-framework"
fig.savefig(out.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
fig.savefig(out.with_suffix(".svg"), metadata={"Date": None})

# Preserve path separators at line breaks while normalizing generated XML whitespace.
svg = out.with_suffix(".svg")
svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
