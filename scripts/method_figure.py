"""The two offline estimators and their shared decode-time cache write (vector PDF)."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon
from figure_style import set_paper_type

set_paper_type()
ROOT = Path(__file__).resolve().parents[1]
W, H = 452, 193
fig = plt.figure(figsize=(W/72, H/72))
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(H, 0), aspect='equal')
ax.set_axis_off()
ink, muted, neutral = '#20282c', '#48545a', '#9da7a8'
teal, mint, gold, ivory = '#006553', '#dcf0e9', '#815011', '#fae7b9'


def text(x, y, value, size=11, color=ink, bold=False, ha='center', italic=False):
    ax.text(x, y, value, fontsize=size, va='center', ha=ha, color=color,
            fontweight='bold' if bold else 'normal', fontstyle='italic' if italic else 'normal')


def box(x, y, w, h, face='white', edge=neutral, radius=2.5, lw=.8, ls='-'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={radius}',
                                facecolor=face, edgecolor=edge, linewidth=lw, linestyle=ls))


def path(points, color=muted, lw=1.15, ls='-'):
    ax.plot(*zip(*points), color=color, lw=lw, ls=ls, solid_capstyle='round')


def arrow(start, end, color=muted, lw=1.2, curve=0, ls='-'):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', shrinkA=0, shrinkB=0,
                                mutation_scale=8, lw=lw, color=color, linestyle=ls,
                                connectionstyle=f'arc3,rad={curve}'))


def card(x, y, w, title, color, fill):
    box(x+4, y-4, w, 29, '#edf0ef', neutral)
    box(x+2, y-2, w, 29, '#f6f7f6', neutral)
    box(x, y, w, 29, fill, color, lw=1.05)
    text(x+w/2, y+8, title, 11, color, bold=True)
    # A miniature bundle of cue-specific directions (schematic).
    for dx,dy in [(0,0),(12,2),(24,-2)]:
        arrow((x+w/2-18+dx, y+24),(x+w/2-12+dx, y+18+dy),color,.95)


def token(x, y, w, value, fill='white', edge=neutral, bold=False, dashed=False):
    box(x,y,w,22,fill,edge,lw=1.15 if bold else .8,ls=(0,(3,2)) if dashed else '-')
    text(x+w/2,y+10.9,value,11.5,edge if bold else ink,bold)


# The panel order is temporal; position is shown twice, in reference and decode coordinates.
text(4,10,'A',12.8,teal,True,'left'); text(19,10,'Offline profiling',13,ink,True,'left')
text(208,10,'B',12.8,teal,True,'left'); text(224,10,'Decoding at a sampled cue',13,ink,True,'left')
path([(4,22),(188,22)],neutral,.65); path([(208,22),(448,22)],neutral,.65)
path([(198,26),(198,183)],'#d6dcdb',.7)
text(4,37,'Frozen reference trace',11,muted,ha='left')
token(5,51,39,r'$x_{j-1}$',mint,teal,True)
token(49,51,35,'Wait',ivory,gold,True)
text(98,61,'…',13)
token(113,51,61,'</think>')
text(24,85,r'$\nabla_{\delta_{j-1}} J$',12,teal); text(75,85,r'$\nabla_{V_j} J$',12,gold)
path([(15,92),(15,101)],teal)
arrow((15,101),(15,115),teal)
text(42,104,r'reads $t\geq j$',10.4,teal)
path([(68,92),(68,99),(138,99)],gold,1.1,(0,(3,2)))
arrow((138,99),(138,113),gold,ls=(0,(3,2)))
card(12,121,66,'Bank D',teal,mint)
card(111,121,66,'Bank G',gold,'#fff6e4')
text(94,135,'or',10.8,muted,italic=True)
path([(44,153),(44,168),(140,168),(140,153)],muted,.8)
arrow((141,168),(222,168),ink)
text(167,181,r'$g_{\mathrm{Wait},\ell}$',11.2,teal)

# The arrow out of the attention read leads to the first prediction it can affect.
text(212,37,'Generated prefix',11,muted,ha='left')
text(435,37,'next',11,muted,italic=True)
text(218,62,'…',13)
token(235,51,43,r'$x_{p-1}$',mint,teal,True)
arrow((281,62),(299,62))
token(303,51,43,'Wait',ivory,gold,True)
text(324.5,85,r'$x_p$',10.7,ink)
token(417,51,30,'?',dashed=True)
arrow((324.5,93),(324.5,108),gold)
box(296,112,98,25,'#edf2f2','#57676b',radius=5,lw=1.05)
text(345,124.5,'Attention at '+r'$p$',11.2,ink,True)
path([(394,125),(432,125),(432,86)],ink)
arrow((432,86),(432,76),ink)

# Separate K/V rows and one highlighted predecessor column. The open arc shows
# a norm-preserving rotation; the up-arrow is a read of the edited value.
text(216,112,'K',11,muted,True);text(216,141,'V',11,muted,True)
for i,x in enumerate([226,242,258]):
    for y in [103,131]:
        if i==2 and y==131:continue
        box(x,y,13,18,'#f0f2f2',neutral,1.5,.7)
        path([(x+3,y+12),(x+7,y+7),(x+10,y+9)],neutral,.65)
box(257,129,17,22,mint,teal,2,1.2)
path([(258,76),(265,87),(265,100)],'#809692',.85,(0,(2,2)))
arrow((260,144),(271,135),teal,1.1)
text(251,163,'cache',10.5,muted)
path([(222,168),(284,168),(284,151)],teal)
arrow((284,151),(273,145),teal)
path([(274,137),(280,137)],teal,1.65)
arrow((280,137),(295,125),teal,1.65)
text(352,155,'Rotate the cached value',10.8,teal)
# A geometric inset shows the old/new value at the same norm.
cx,cy=330,180
ax.add_patch(Arc((cx,cy),29,29,theta1=299,theta2=333,color='#98aaa6',lw=.75))
arrow((cx,cy),(342.92,173.42),muted,1.1)
arrow((cx,cy),(337.03,167.32),teal,1.65)
text(349,175,r'$v$',11,muted);text(340,163,r"$v'$",11,teal)
text(398,177,r"$\|v'\|=\|v\|$",11.5,ink)
fig.savefig(ROOT/'figures/method-framework.pdf',metadata={'CreationDate':None,'ModDate':None})
