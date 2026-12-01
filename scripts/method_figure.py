"""Figure 1. Real reference fragments and a controlled, illustrative attention mixture."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
import numpy as np

from figure_style import set_paper_type

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'data/figure1_overview.json').read_bytes())
set_paper_type()
W,H=452,248
fig=plt.figure(figsize=(W/72,H/72),facecolor='white')
ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0),aspect='equal')
ax.set_axis_off()
ink, slate, rule='#182e3c','#435763','#9cabb2'
jade, mint='#006954','#d9eee6'
ochre, honey='#794a08','#ffe1a3'
blue, pale='#345879','#e8eff5'
coral='#b24a3c'


def text(x,y,s,sz=11,color=ink,ha='center',bold=False,italic=False):
    ax.text(x,y,s,ha=ha,va='center',color=color,fontsize=sz,
            fontweight='bold' if bold else 'normal',fontstyle='italic' if italic else 'normal')


def block(x,y,w,h,fc,ec='none',lw=.7,r=2.2):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=0,rounding_size={r}',
                                facecolor=fc,edgecolor=ec,linewidth=lw))


def path(pts,c=rule,lw=.85,ls='-'):
    ax.plot(*zip(*pts),c=c,lw=lw,ls=ls,solid_capstyle='round',solid_joinstyle='round')


def arrow(pts,c=ink,lw=1.1,ls='-',ms=8):
    if len(pts)>2:path(pts[:-1],c,lw,ls)
    ax.add_patch(FancyArrowPatch(pts[-2],pts[-1],arrowstyle='-|>',mutation_scale=ms,
                                 color=c,lw=lw,ls=ls,shrinkA=0,shrinkB=0))


def stage(y,letter,heading):
    block(4,y-8,15.5,16,ink,r=2)
    text(11.8,y,letter,11.8,'white',bold=True)
    text(26,y,heading,13,ink,'left',True)


def cue(x,y):
    block(x,y-8,31,16,honey,ochre,.7,2.4)
    text(x+15.5,y,'Wait',11.1,ochre,bold=True)


def edit_tag(x,y):
    block(x,y,66,19,jade,r=3)
    text(x+33,y+9.5,'Edit for Wait',10.8,'white',bold=True)


stage(11,'A','Offline profile')
text(448,11,'Learn from completed reference traces',11,slate,'right',italic=True)
path([(4,24),(448,24)],'#c0cace',.65)
# The actual fragments are aligned on the cue. Color marks its predecessor's
# position, not an insertion or deletion of the punctuation in these answers.
block(5,32,258,58,'#eff4f5',r=4)
for i,s in enumerate(DATA['snippets']):
    y=47+25*i
    text(88 if s['predecessor']=='.' else 86.5,y,s['before'],11.0,ink,'right')
    text(89.8,y,s['predecessor'],11.6,jade,bold=True)
    path([(86,y+6.5),(94,y+6.5)],jade,1.65)
    cue(97,y)
    text(128.8,y,s['continuation'],10.8,ink,'left')
    text(255,y,'</think>',10.4,slate,'right')
# Return credit from the cue and remaining prediction rows to the marked address.
path([(100,83),(100,87),(208,87),(208,83)],'#80919b',.8)
arrow([(177,88),(177,97),(90,97),(90,82)],jade,.85,ms=6.7)
text(134,108,'Trace later predictions back to the preceding value',10.5,jade,italic=True)
arrow([(266,61),(283,61)],slate)
text(292,41,'Favor ending the thought',10.6,ink,'left')
text(292,54,'over another reflection cue.',10.6,ink,'left')
edit_tag(291,68)
text(363,77.5,'shared across traces',10.3,slate,'left',italic=True)

stage(130,'B','Online intervention')
text(448,130,'Keep the sampled Wait and steer the next prediction',11,slate,'right',italic=True)
path([(4,143),(448,143)],'#c0cace',.65)
text(7,157,'Generated text',10.5,slate,'left')
text(32,178,'… 2',11,ink,'right')
text(34,178,'.',12,jade,bold=True)
path([(31,184.5),(38,184.5)],jade,1.65)
cue(42,178)
path([(34.5,187.5),(34.5,199)],'#8ca49e',.8,(0,(2,2)))
block(4,202,58,20,mint,jade,.85,2.5)
text(33,212,'Stored value',10.2,jade)
edit_tag(74,202.5)
arrow([(57.5,187),(57.5,193),(106.5,193),(106.5,201)],ochre,.95)
arrow([(73,212),(63,212)],jade,1.05,ms=6.7)
text(6,234,'The text stays intact.',10.2,slate,'left',italic=True)

path([(144,151),(144,236)],'#cad4d8',.7)
text(153,157,'Attention blends the values',11.3,ink,'left',True)
text(447,157,'Two-feature example',10.1,slate,'right',italic=True)
# Each glyph has two coordinates. Equal attention shares are represented by using
# the exact arithmetic mean; unchanged context is displayed twice for comparison.
example=DATA['attention_example']
v=np.array(example['previous_value'],dtype=float); vp=np.array(example['edited_value'],dtype=float)
m=np.array(example['other_values_mean'],dtype=float); a=example['previous_attention_share']
o=(1-a)*m+a*v; op=(1-a)*m+a*vp
assert np.allclose(np.linalg.norm(v),np.linalg.norm(vp)) and np.allclose(op-o,a*(vp-v))
# This value change is attainable under the reported unit-strength tangent update.
u=v/np.linalg.norm(v);g=np.array([np.sqrt(7)/4,3/4])
z=u+g-(u@g)*u
assert np.allclose(np.linalg.norm(v)*z/np.linalg.norm(z),vp)


def glyph(x,y,vec,highlight=False):
    width=44
    block(x,y-7,width,14,'#e1efe9' if highlight else '#f1f4f6',
          jade if highlight else '#b6c0c6',.75,2)
    for i,val in enumerate(vec):
        if val>0:
            ax.add_patch(Rectangle((x+3,y-4.5+i*5.2),val*3.8,3.5,fc=(blue,coral)[i],ec='none'))


# Both paths use the same other-value pool. Its two branches are illustrative
# equal shares, so the shift in the edited column appears at half size on the right.
text(245,173,'Value before Wait',10.3,slate)
text(348,173,'Other values',10.3,slate)
text(424,173,'Readout',10.3,slate)
for y,label,prev,read,edited in [(187,'No edit',v,o,False),(217,'With edit',vp,op,True)]:
    text(153,y,label,10.4,jade if edited else slate,'left',bold=edited)
    glyph(223,y,prev,edited)
    glyph(399,y,read,edited)
    path([(269,y),(383,y)],slate,1.0)
    arrow([(383,y),(397,y)],slate,1.45,ms=7)
glyph(320,202,m)
path([(365,202),(373,202)],slate,1.0)
for y in (187,217):
    path([(373,202),(383,y)],slate,1.0)
text(301,237,'Half the attention on this position, half on the rest.',10.2,slate,italic=True)
fig.savefig(ROOT/'figures/method-framework.pdf',metadata={'CreationDate':None,'ModDate':None})
