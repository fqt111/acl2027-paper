"""Rebuild the original vector schematic; bank strips are measured DS7 coefficients."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch,FancyBboxPatch,Polygon,Circle,Arc,Rectangle
from matplotlib.colors import LinearSegmentedColormap,TwoSlopeNorm
P=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.family':'DejaVu Sans','mathtext.fontset':'dejavusans','pdf.fonttype':42,'axes.linewidth':.5})
fig=plt.figure(figsize=(7.55,4.38));ax=fig.add_axes([.005,.012,.99,.976])
ax.set(xlim=(0,180),ylim=(0,103));ax.set_axis_off()
ink='#172e40';mute='#485c69';soft='#9aabb3';bg1='#f0f5fc';bg2='#f0f7f3';blue='#375b95';amber='#975719';amberbg='#ffe5bc';green='#106d61';greenbg='#cdece0'
def label(x,y,s,sz=7.5,c=ink,bold=False,align='left',va='center'):
    return ax.text(x,y,s,fontsize=sz,ha=align,va=va,color=c,weight='bold' if bold else 'normal')
def box(x,y,w,h,color,edge='none',lw=.7,r=1.5,**kw):
    artist=FancyBboxPatch((x,y),w,h,boxstyle=f'round,pad=.03,rounding_size={r}',facecolor=color,edgecolor=edge,linewidth=lw,**kw);ax.add_patch(artist);return artist
def chip(x,y,w,h,t,fc='white',ec=soft,tc=ink,sz=7.7,**kw):
    box(x,y,w,h,fc,ec,r=1,**kw);label(x+w/2,y+h/2,t,sz,tc,align='center')
def arrow(a,b,c=ink,lw=1.1,ms=8,curve=0,ls='-'):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',color=c,lw=lw,mutation_scale=ms,connectionstyle=f'arc3,rad={curve}',linestyle=ls,shrinkA=0,shrinkB=0))
def panel(y,h,tag,name,sub,color,accent):
    box(.7,y,178.6,h,color,r=2)
    box(3.9,y+h-8,6.8,5.7,accent,r=1.25)
    label(7.3,y+h-5.1,tag,8.2,'white',True,'center')
    label(13,y+h-5.1,name,10.6,ink,True)
    label(176,y+h-5.1,sub,7.1,mute,align='right')
def rule(x,y1,y2):
    ax.plot([x,x],[y1,y2],color='#d2dde3',lw=.7)
panel(54,48,'A','Estimate cue-specific directions','Offline  ·  frozen checkpoint',bg1,blue)
panel(1,47,'B','Edit what the sampled cue can read','Online  ·  ordinary autoregressive decoding',bg2,green)
for x in [60.3,118.9]:rule(x,57,91)
for x in [56.4,116.7]:rule(x,4,37.4)
# A. Reference: one shared position grid for tokens and projection columns.
label(4.8,88.8,'Reference thinking trace',8.25,bold=True)
for x,w,t,fc,ec in [(5,6,'…','white',soft),(12.2,9,'prev.','white',soft),(22.4,10,'Wait',amberbg,amber),(33.6,6.2,'…','white',soft),(41,15.8,'</think>','white',soft)]:
    chip(x,78.2,w,5.9,t,fc,ec,amber if t=='Wait' else ink,7.5)
label(27.4,75.4,r'$j$  cue',6.8,amber,align='center')
ax.plot([6,6,39,39],[73.2,71.6,71.6,73.2],color=blue,lw=1)
label(5,67.4,'Contrast close with the strongest',7.25)
label(5,63.7,'of 12 cues at each pre-close row.',7.25)
label(5,58.9,r'$J_i =$ mean logit margin',7.7,blue,True)
# A. Actual layer stack and value site.
label(64,88.8,'Differentiate at the cue',8.25,bold=True)
for x,y,w,h,fc in [(65.8,76.5,19.8,6.3,'#d9e5f4'),(64.8,74.6,19.8,6.3,'#e4edf8'),(63.8,72.7,19.8,6.3,'white')]:
    box(x,y,w,h,fc,blue,.65,r=.55)
label(73.6,75.8,r'layer $\ell$',7.6,blue,True,'center')
for i,k in enumerate(('Q','K','V')):
    chip(64.0+i*7.1,65.3,6.1,4.8,k,amberbg if k=='V' else 'white',amber if k=='V' else soft,amber if k=='V' else mute,7)
arrow((81.2,72.3),(81.2,70.45),blue,.9,6)
arrow((56.7,76.4),(62.9,76.4),blue,.95,7)
arrow((113.5,69.0),(121.0,69.0),blue,.95,7)
arrow((85.1,67.7),(91.1,67.7),amber)
label(93.1,69.2,r'$\nabla_{v_{j,\ell}} J_i$',9.3,amber,True)
label(64.0,59.8,'One gradient per cue occurrence.',7.25)
# A. Real direction strips with a shared signed scale.
label(122.4,88.8,'Build a lookup bank',8.25,bold=True)
label(122.4,84.1,'Mean within question, then across questions.',7.1)
data=json.loads((P/'data/method_figure_excerpt.json').read_text())['entries']
cm=LinearSegmentedColormap.from_list('signed',['#a35433','#faf7ec','#136d67']);limit=max(abs(v) for row in data.values() for v in row);nm=TwoSlopeNorm(0,-limit,limit)
for iy,(key,vec) in enumerate(data.items()):
    y=77.9-iy*5.1
    if key=='Wait':box(121.5,y-2.1,54,4.2,'#fbeedc',r=.5)
    label(122.4,y,key,6.75,amber if key=='Wait' else mute,bold=(key=='Wait'))
    for ix,v in enumerate(vec):ax.add_patch(Rectangle((140+ix*2.65,y-1.6),2.52,3.15,fc=cm(nm(v)),ec='white',lw=.18))
label(122.4,58.9,r'$G_{r,\ell}$',9.4,green,True);label(133.1,58.9,'DS7 · layer 17 · 12 components shown',6.65,mute)
arrow((151.5,53.9),(151.5,48.3),green,1.3)
# B. Trigger: the supplied token has already been sampled.
label(4.8,35.7,'Observe a generated cue',8.25,bold=True)
chip(5,25.5,11,5.9,'prev.');chip(19.3,25.5,12.8,5.9,'Wait',amberbg,amber,amber,8.1)
chip(36.7,25.5,12,5.9,'?', 'white',soft,mute,8)
arrow((16.7,28.45),(18.7,28.45),mute,.7,5);arrow((32.9,28.45),(36.1,28.45),mute,.7,5)
for x,txt in [(10.5,r'$p-1$'),(25.7,r'$p$'),(42.7,r'$p+1$')]:label(x,22.6,txt,7.1,align='center')
label(5,16.1,'The emitted ID selects the bank row.',7.1)
label(5,10.5,'The cue stays in the visible prefix.',7.1,amber,True)
# B. Layer memory: show separate K/V storage, and the actual single address.
label(60,35.7,'Write one cached position',8.25,bold=True)
for i,s in enumerate(('…',r'$p-2$',r'$p-1$')):label(73.5+i*12.9,30.6,s,7.1,align='center')
for j,k in enumerate(('K','V')):
    y=22.9-6.6*j;label(62.6,y+2.45,k,7.6,mute,True,'center')
    for i in range(3):
        hit=j==1 and i==2;chip(67.6+12.9*i,y,11.7,4.9,r"$v'$" if hit else ('•' if i else '…'),greenbg if hit else 'white',green if hit else soft,green if hit else soft,7.6)
arrow((105.8,18.7),(119.2,18.7),green,1,7)
label(60,10.5,'Keys and neighboring values are retained.',6.95)
# B. Per-head geometry: both vectors terminate on the same circle.
label(120.5,35.7,'Rotate each KV-head value',8.25,bold=True)
cx,cy,rad=133.2,20.8,8.8
ax.add_patch(Circle((cx,cy),rad,fill=False,ls='--',lw=.7,ec='#86a99c'))
def xy(deg):
    return (cx+rad*np.cos(np.deg2rad(deg)),cy+rad*np.sin(np.deg2rad(deg)))
arrow((cx,cy),xy(-14),mute,1.0,7);arrow((cx,cy),xy(23),green,1.5,8)
ax.add_patch(Arc((cx,cy),8,8,theta1=-14,theta2=23,lw=.75,color=amber))
label(142,17.1,r'$v$',7.4,mute);label(141.6,25.8,r"$v'$",7.6,green)
label(147.4,23.0,r"$\|v'\|=\|v\|$",8.6,green)
label(147.4,18.0,'Tangent update',7,mute)
label(120.5,8.4,'Attention at p uses the edited V.',7.1)
label(120.5,4.7,'The next prediction can change.',7.1,green,True)
fig.savefig(P/'figures/method-framework.pdf',bbox_inches='tight',pad_inches=.02)
