"""Mechanism diagram. Only panel C encodes measurements; panels A/B encode causal structure."""
from pathlib import Path
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

from figure_style import set_paper_type

set_paper_type()
ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT/'data/figure1_profile_coordinates.json').read_text())
WIDTH, HEIGHT = 452, 251
fig = plt.figure(figsize=(WIDTH/72, HEIGHT/72), facecolor='white')
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0), aspect='equal')
ax.set_axis_off()
INK, SLATE, RULE = '#152d40', '#465c69', '#9dabb4'
JADE, JADE_TINT = '#006651', '#d6eee6'
SAFFRON, CUE_FILL = '#845211', '#ffda86'
PLUM, LILAC = '#664082', '#ece3f5'
ICE, LIGHT = '#e8eff4', '#f4f7f9'


def label(x, y, s, *, size=10.6, color=INK, align='center', bold=False, italic=False):
    ax.text(x, y, s, fontsize=size, ha=align, va='center', color=color,
            fontweight='bold' if bold else 'normal', fontstyle='italic' if italic else 'normal')


def rect(x, y, w, h, fill, stroke='none', lw=.75, corner=0):
    if corner:
        shape = FancyBboxPatch((x,y), w,h, boxstyle=f'round,pad=0,rounding_size={corner}',
                               facecolor=fill,edgecolor=stroke,linewidth=lw)
    else:
        shape = Rectangle((x,y),w,h,facecolor=fill,edgecolor=stroke,linewidth=lw)
    ax.add_patch(shape)


def line(points, color=RULE, width=1.05, dashed=False):
    x,y=zip(*points)
    ax.plot(x, y, lw=width, color=color, ls=(0,(3,2)) if dashed else '-',
            solid_joinstyle='round', solid_capstyle='round')


def arrow(points, color=INK, width=1.25, dashed=False):
    if len(points)>2:
        line(points[:-1],color,width,dashed)
    ax.add_patch(FancyArrowPatch(points[-2],points[-1],arrowstyle='-|>',mutation_scale=8.5,
                                 lw=width,color=color,shrinkA=0,shrinkB=0,
                                 linestyle=(0,(3,2)) if dashed else '-'))


def title(x,y,letter,s):
    rect(x,y-7.9,15.6,15.6,INK,corner=2.2)
    label(x+7.8,y,letter,size=11.5,color='white',bold=True)
    label(x+21.5,y,s,align='left',size=12.3,bold=True)


def token(x, y, w, s, fill, edge, color, bold=False):
    rect(x,y,w,21,fill,edge,.85,3)
    label(x+w/2,y+10.5,s,size=12,color=color,bold=bold)


# A single decoding event. The addresses in the top row align with their cache columns.
title(4,11,'A','After sampling a cue, edit one cached value')
line([(4,24),(448,24)],'#c5cdd2',.65)
label(13,44,'Prefix',align='left',italic=True,color=SLATE)
token(51,34,55,r'$x_{p-2}$',LIGHT,RULE,INK)
token(109,34,73,r'$x_{p-1}$',LIGHT,RULE,INK)
arrow([(187,44.5),(250,44.5)],RULE,.85)
token(253,34,48,'Wait',CUE_FILL,SAFFRON,SAFFRON,True)
label(307,44,r'$x_p$'+', sampled',align='left',size=10.6)
token(387,34,59,r'$x_{p+1}$','white',RULE,INK)
label(377,96,'next draw',size=10.3,color=SLATE,italic=True)

# Two earlier positions, one layer and one KV head. Only one cell is written.
rect(47,65,139,55,'#e8eef1',corner=3)
label(42,79,'K',align='right',size=11,bold=True,color=SLATE)
label(42,104,'V',align='right',size=11,bold=True,color=JADE)
for x,w in ((51,55),(110,72)):
    rect(x,69,w,20,'white','#bfcbd1',.65,1.8)
rect(51,94,55,22,'white','#bfcbd1',.65,1.8)
rect(110,94,72,22,JADE_TINT,JADE,1.4,1.8)
label(78.5,79,r'$k_{p-2}$'); label(146,79,r'$k_{p-1}$')
label(78.5,105,r'$v_{p-2}$'); label(146,105,r"$v\mapsto\,v'$",size=13,color=JADE)
line([(78.5,56),(78.5,64)],RULE,.75,True); line([(146,56),(146,64)],RULE,.75,True)
label(116.5,130,'One head at layer '+r'$\ell$',size=10.3,color=SLATE,italic=True)
# The sampled ID selects a direction (dashed route); the resulting value is read (solid route).
arrow([(258,55),(246,65),(195,65),(195,91),(178,96)],SAFFRON,1.0,True)
label(221,77,'lookup',size=10.4,color=SAFFRON,italic=True)
label(220,89,'G or D',size=10.3,color=SAFFRON)
arrow([(277,56),(277,92)],'#304f72',1.15)
rect(252,95,83,22,'#e0ebf8','#304f72',.95,4)
label(293.5,106,'Attention at '+r'$p$',size=11.5,color='#304f72',bold=True)
arrow([(183,106),(250,106)],JADE,1.6)
label(218,119,'read',size=10.3,color=JADE,italic=True)
arrow([(336,106),(416.5,106),(416.5,56)],'#304f72',1.25)

# B. A structural causal matrix, not measured attention weights.
rect(2,145,207,104,'#f0f6f4',corner=4)
title(8,156,'B','Profile D on a fixed trace')
label(59,176,'Value address',align='left',size=10.1,color=SLATE)
mx,my,cw,ch=53,195,26.0,14.7
for col,txt in enumerate((r'$j-1$',r'$j$',r'$j+1$')):
    label(mx+cw*(col+.5),my-6.5,txt,size=9.7,color=SLATE)
for row,txt in enumerate((r'$j-1$',r'$j$ (cue)',r'$j+1$')):
    label(mx-4,my+ch*(row+.5),txt,align='right',size=10.2,color=INK)
    for col in range(3):
        valid=col<=row
        rect(mx+cw*col,my+ch*row,cw-.75,ch-.8,
             JADE if col==0 and row>0 else '#bbc8cb' if valid else 'white',
             '#cdd7d6' if not valid else 'none',.45)
label(8,176,'Query',align='left',size=10.2,color=SLATE)
line([(mx-1,my+ch-.4),(mx+cw*3,my+ch-.4)],SAFFRON,1.0)
for y, fill, border, name in [
        (194,'#bbc8cb','#bbc8cb','other read'),
        (211,JADE,JADE,r'read of $v+\delta$'),
        (231,'white','#aebcbb','masked')]:
    rect(137,y,7.8,7.8,fill,border,.7)
    label(148,y+4.0,name,align='left',size=10,color=JADE if fill==JADE else SLATE)

# C. Same numerical scale on both banks. Component indices are chosen before inspecting values.
rect(213,145,237,104,'#f4f2f7',corner=4)
title(220,156,'C','Wait directions: DS7, layer 17')

for x,txt,color in [(228,'D: predecessor cache',JADE),(352,'G: cue value',PLUM)]:
    rect(x,170.7,6.9,7.9,JADE if color==JADE else LILAC,color,.8)
    label(x+10.8,175,txt,size=10.5,color=color,align='left')
values={k:EXAMPLE['banks'][k]['components'] for k in ('D','G')}
assert EXAMPLE['token_id']==14190 and all(len(v)==8 for v in values.values())
x0,x1,zero,scale=246,442,205.5,156
for q in (-.1,0,.1):
    y=zero-q*scale
    line([(x0,y),(x1,y)],'#9aa4b2' if q==0 else '#d6d4dc',.75 if q==0 else .5)
    label(x0-3,y,('0' if q==0 else '+.1' if q>0 else '−.1'),size=9.8,align='right',color=SLATE)
for i in range(8):
    mid=x0+(i+.5)*(x1-x0)/8
    for offset,k,color in [(-3.9,'D',JADE),(3.9,'G',PLUM)]:
        value=values[k][i]
        y=zero-value*scale
        rect(mid+offset-2.8,min(zero,y),5.6,abs(y-zero),JADE if k=='D' else LILAC,
             'none' if k=='D' else PLUM,0 if k=='D' else .65)
    label(mid,232,str(i+1),size=10,color=SLATE)
label((x0+x1)/2,244,'First 8 of 512 coordinates',size=10.2,color=SLATE)
fig.savefig(ROOT/'figures/method-framework.pdf',metadata={'CreationDate':None,'ModDate':None})
