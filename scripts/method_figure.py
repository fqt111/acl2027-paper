"""Render the offline direction estimator and the online cached-value intervention."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MplPath
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

from figure_style import set_paper_type


ROOT = Path(__file__).resolve().parents[1]
overview = json.loads((ROOT / "data/figure1_overview.json").read_text())
source = json.loads((ROOT / "data/figure1-read-example.json").read_text())
ref = overview["reference_read"]
first, second = overview["snippets"]
assert source["source_trace_sha256"] == ref["teacher_input_sha"] == first["teacher_input_sha256"]
assert source["source_bank_sha256"] == ref["g_sha"]
assert source["selection"] == ref["selection"]
assert first["cue_position_zero_based"] == ref["selection"]["address"] + 1
assert first["continuation"].startswith(",") and second["predecessor"] == "?"
for row in ref["rows"]:
    assert np.isclose(row["alpha"] + row["remaining"], 1)
    assert np.isclose(row["shift_norm"], ref["delta_norm"] * row["alpha"])

set_paper_type()
plt.rcParams.update({"svg.hashsalt": "cue-direction-and-cache-read", "svg.fonttype": "none"})
W, H = 500, 312
fig = plt.figure(figsize=(W/72, H/72), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0), aspect="equal")
ax.axis("off")
INK, MUTED = "#182f39", "#425964"
TEAL, TEAL_DARK, MINT = "#087e70", "#006157", "#caece0"
VIOLET, LILAC, PLUM = "#6a508b", "#e9e1f2", "#493467"
AMBER, GOLD = "#8b5318", "#f7dca3"
OTHER, LINE, WHITE = "#a8b9c5", "#a6b8be", "white"
OFF, ON = "#f7f5fa", "#f1f7f5"


def text(x,y,t,s=10,c=INK,align="left",weight="normal",italic=False,z=7):
    ax.text(x,y,t,ha=align,va="center",fontsize=s,color=c,fontweight=weight,
            fontstyle="italic" if italic else "normal",zorder=z)


def roundbox(x,y,w,h,fill,stroke="none",r=3,lw=.7,z=2):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",
                               fc=fill,ec=stroke,lw=lw,zorder=z))


def rect(x,y,w,h,fill,stroke="none",lw=.5,z=3):
    ax.add_patch(Rectangle((x,y),w,h,fc=fill,ec=stroke,lw=lw,zorder=z))


def poly(points,fill,stroke="none",lw=.6,z=2):
    ax.add_patch(Polygon(points,closed=True,fc=fill,ec=stroke,lw=lw,zorder=z))


def stroke(points,color=LINE,w=.75,dash=False,z=3):
    ax.plot(*zip(*points),color=color,lw=w,solid_capstyle="round",solid_joinstyle="round",
            ls=(0,(2,2)) if dash else "-",zorder=z)


def arrow(a,b,color=INK,w=1.1,tip=7,z=4):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=tip,shrinkA=0,shrinkB=0,
                                 color=color,lw=w,zorder=z))


def curve(a,b,c,d,color=INK,w=1,tip=7,z=4):
    path=MplPath([a,b,c,d],[MplPath.MOVETO,MplPath.CURVE4,MplPath.CURVE4,MplPath.CURVE4])
    ax.add_patch(FancyArrowPatch(path=path,arrowstyle="-|>",mutation_scale=tip,
                                 color=color,lw=w,zorder=z))


def chip(x,y,w,h,t,fill,c,sz=10,bold=True,edge="none"):
    roundbox(x,y,w,h,fill,edge,r=2.3)
    text(x+w/2,y+h/2,t,sz,c,"center","bold" if bold else "normal")


def header(x,phase,title,c):
    text(x,14,phase,9.8,c,weight="bold")
    text(x,30,title,15.5,INK,weight="bold")


def slab(x,y,w,h,top,front,edge):
    # Parallel faces give the layer and cache graphics the same spatial axes.
    dx,dy=5,-3.5
    poly([(x,y),(x+dx,y+dy),(x+w+dx,y+dy),(x+w,y)],top,edge,.55)
    rect(x,y,w,h,front,edge,.6)
    poly([(x+w,y),(x+w+dx,y+dy),(x+w+dx,y+h+dy),(x+w,y+h)],top,edge,.55)


roundbox(2,2,186,308,OFF,"#d5cbdf",6)
roundbox(194,2,304,308,ON,"#c3d8d2",6)
header(13,"OFFLINE","Learn cue directions",VIOLET)
header(207,"ONLINE","Edit after the cue is sampled",TEAL_DARK)

# Two genuine DS7 reference fragments. Different punctuation is the same
# relative address; the detached prefix ends just before the cue.
roundbox(19,48,166,54,"#e6e0eb","#c4bacd",3)
roundbox(16,46,166,54,"#eeeaf2","#ccc3d4",3)
roundbox(12,43,166,54,WHITE,"#b5a9c2",3)
text(19,53,"Completed reference traces",10.3,INK,weight="bold")
for i,rec in enumerate((first,second)):
    y=66+17*i
    prefix = rec["before"] if i == 0 else "… of unity"
    assert i == 0 or rec["before"].endswith("of unity")
    text(76,y+1,prefix,9.8,INK,"right")
    chip(79,y-5.5,13,13,rec["predecessor"],MINT,TEAL_DARK,11)
    chip(95,y-5.5,27,13,rec["cue"],GOLD,AMBER,9.7)
    tail = ", hold on …" if i==0 else ", not …"
    text(124,y+1,tail,9.3,MUTED)
stroke([(85,98),(85,104),(52,104),(52,110)],TEAL,.85)

# A few planes stand for selected transformer layers. On each plane, only
# the last column corresponds to the predecessor's V at that layer.
text(14,117,"V before the cue",10.6,INK,weight="bold")
for j in range(3):
    x=17+j*2.0; y=133+j*7
    slab(x,y,50,7,"#dae1e8","#edf0f4","#a4afb9")
    for col in [1,2,3]:
        stroke([(x+12.5*col,y+.5),(x+12.5*col,y+6.6)],"#b5c2c9",.55)
    rect(x+37.5,y+.4,12.2,6.1,"#67b6a0")
text(14,166,"selected layers",9.3,MUTED,italic=True)
roundbox(97,117,79,44,"#f1ebf7","#c8b7d8",3)
text(136.5,128,"Suffix logits",10.7,PLUM,"center","bold")
text(136.5,146,"close − max(cues)",9.7,PLUM,"center")
curve((107,162),(100,178),(78,173),(69,155),VIOLET,1.2,7.5)
text(96,180,"gradient",9.1,VIOLET,"center",italic=True)
stroke([(135,99),(135,112)],VIOLET,.8)
arrow((135,111),(135,116),VIOLET,.8,6)
arrow((49,171),(49,189),VIOLET,1,7)

# The bank is indexed by cue and layer. The tooth pattern on the open card
# is taken from the actual stored head direction; other entries stay closed.
text(14,199,"Average by question",11.3,INK,weight="bold")
text(14,213,"Pool repeats within each trace.",9.1,MUTED)
arrow((49,218),(49,223),VIOLET,.8,5)
roundbox(24,230,139,61,"#e3d9ed","#b5a0c8",3)
roundbox(20,227,139,61,"#ede6f4","#b5a0c8",3)
roundbox(16,224,139,61,WHITE,"#9e84b4",3)
text(23,236,"Direction bank",11.4,PLUM,weight="bold")
text(23,249,"one entry per cue and layer",9.2,MUTED)
chip(23,258,34,18,"Wait",GOLD,AMBER,10.1)
chip(61,258,26,18,"But","#f1edf5",PLUM,9.5,False)
text(92,267,"…",11.2,MUTED)
values=np.array(source["direction_head0"][:12],dtype=float)
scale=8/max(abs(values))
stroke([(103,266),(148,266)],"#b3a2bf",.6)
for i,v in enumerate(values):
    height=abs(v)*scale
    rect(104+i*3.5,266-height if v>0 else 266,2.5,height,VIOLET)
text(94,300,"Checkpoint-specific directions",9.2,MUTED,"center",italic=True)

# Live cue and predecessor are visibly different tokens. Grid is a selected
# layer prior to processing the sampled cue, so its final stored token is ".".
text(208,51,"Generated tokens",10.1,MUTED,italic=True)
text(286,66,"… be 2",15.5,INK,"right")
chip(290,56,22,21,".",MINT,TEAL_DARK,17,edge=TEAL)
chip(317,56,42,21,"Wait",GOLD,AMBER,14.4)
text(364,66,", hold on …",14.5,INK)
text(338,47,"sampled cue",9.4,AMBER,"center",italic=True)
stroke([(301,78),(301,85),(454,85),(454,112),(440,112)],TEAL,.85,True)
text(312,102,"Prefix cache at one layer",11.5,INK,weight="bold")
cols=(337,372,407)
for x,word in zip(cols,["…","2","period"]):
    text(x+12,114,word,10.2,TEAL_DARK if word=="period" else MUTED,"center",
         "bold" if word=="period" else "normal")
for i in range(2,-1,-1):
    slab(329+i*1.6,125-i*2.3,108,37,"#e4ecec","#f1f5f4","#a6b8b5")
for col,x in enumerate(cols):
    rect(x-3,128,30,12,"#e0e7e9","#bbc8ca",.5)
    rect(x-3,144,30,14,TEAL if col==2 else "#d8e6e1",
         TEAL_DARK if col==2 else "#b0c4bc",.5)
text(324,134,"K",10.4,MUTED,"right","bold")
text(324,151,"V",10.4,TEAL_DARK,"right","bold")
text(419,134,"fixed K",9.2,MUTED,"center")
text(419,151,"V′",11.5,WHITE,"center","bold",True)


# The norm-preserving construction is schematic in a plane. The original
# and rotated values have the same radius; the depicted angle is illustrative.
text(207,110,"Rotate V",11.5,INK,weight="bold")
cx,cy,rad=245,149,23.5
ax.add_patch(Circle((cx,cy),rad,fc="#f5eff8",ec="#d9cce2",lw=.7,zorder=2))
ax.add_patch(Arc((cx,cy),2*rad,2*rad,theta1=323,theta2=360,color=VIOLET,lw=1.1,zorder=4))
arrow((cx,cy),(cx+rad,cy),MUTED,1.2,7.8)
angle=np.deg2rad(37)
arrow((cx,cy),(cx+rad*np.cos(angle),cy-rad*np.sin(angle)),TEAL_DARK,1.65,8)
ax.add_patch(Circle((cx,cy),1.2,fc=INK,ec="none",zorder=6))
text(272,151,"V",9.8,MUTED,italic=True)
text(265,130,"V′",10,TEAL_DARK,weight="bold",italic=True)
text(245,180,"same norm",9.3,MUTED,"center",italic=True)
curve((336,78),(329,96),(273,95),(246,123),AMBER,1.25,8)
text(270,91,"triggers edit",9.1,AMBER,"center",italic=True)
curve((274,133),(299,181),(380,181),(415,159),TEAL_DARK,1.25,8)
text(338,181,"write V′",9.2,TEAL_DARK,"center",italic=True)

# Handoff between the two panels bypasses all cache slots except the one
# reached through the rotation. The amber cue chooses the stored direction.
stroke([(157,265),(180,265),(180,193),(208,193)],VIOLET,1.65)
curve((208,193),(221,193),(220,174),(230,164),VIOLET,1.65,8)
roundbox(161,185.7,59,14.6,LILAC,"#bca6cd",r=3,z=5)
text(190.5,193,"Wait direction",9.1,PLUM,"center","bold")


# Fan the shared V' into two controlled attention reads. The rest of each
# query's pool includes all positions it can attend to at that time.
text(207,211,"Attention pooling",11.5,INK,weight="bold")
for end,control,row in zip((271,419),((343,194),(418,207)),ref["rows"]):
    curve((423,161),(443,189),control,(end,227),TEAL,23*row["alpha"],8.1,z=3)
for i,(name,row) in enumerate(zip(["Wait query","Next comma query"],ref["rows"])):
    x=209+i*144
    roundbox(x,229,132,63,WHITE,"#a4bfb8",4)
    text(x+8,240,name,11.1,INK,weight="bold")
    # The first group pools positions 0..337; 338, 339, 340 and 341
    # are token 2, period, cue and comma. These are measured masses.
    group=[row["mass_older_than_338"],row["weight_338"],row["alpha"],row["weight_cue"],row["weight_next"]]
    assert np.isclose(sum(group),1)
    palette=["#adbecb","#d2dce3",TEAL,"#899fad","#e0e7e9"]
    left=x+8; width=83
    for amount,c in zip(group,palette):
        if amount>0:
            rect(left,251,width*amount,12,c)
            left+=width*amount
    arrow((x+93,257),(x+104,257),MUTED,.85,6)
    ax.add_patch(Circle((x+115,257),8.0,fc="#f2f6f5",ec="#9fb5ad",lw=.65,zorder=4))
    text(x+115,257,"Σ",10.4,INK,"center")
    text(x+8,277,f"{row['alpha']:.2%}",11.2,TEAL_DARK,weight="bold")
    text(x+49,277,"on the period",9.5,MUTED)
rect(211,298,8,6,TEAL)
text(222,301,"edited V′",9.1,TEAL_DARK)
rect(270,298,8,6,OTHER)
text(282,301,"other attended values",9.1,MUTED)

stem=ROOT/"figures/method-framework"
fig.savefig(stem.with_suffix(".pdf"),metadata={"CreationDate":None,"ModDate":None})
fig.savefig(stem.with_suffix(".svg"),metadata={"Date":None})
svg=stem.with_suffix(".svg")
svg.write_text("\n".join(s.rstrip() for s in svg.read_text().splitlines())+"\n")
