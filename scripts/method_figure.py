"""Vector diagram of cue-site profiling and a post-sampling predecessor-cache edit."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
P=Path(__file__).resolve().parents[1]
plt.rcParams.update({"pdf.fonttype":42,"font.family":"DejaVu Sans","mathtext.fontset":"dejavusans"})
fig,ax=plt.subplots(figsize=(7.45,3.05))
fig.subplots_adjust(left=.012,right=.992,bottom=.02,top=.985)
ax.set(xlim=(0,100),ylim=(0,42));ax.axis('off')
ink='#172a38';muted='#435863';edge='#a6b8bf';light='#f3f6f7'
gold='#945218';goldfill='#fbebd5';teal='#00695d';greenfill='#dbf1eb'
def text(x,y,s,sz=8,**kw):
    ax.text(x,y,s,fontsize=sz,va='center',ha=kw.pop('ha','left'),color=kw.pop('color',ink),**kw)
def box(x,y,w,h,t,fill=light,line=edge,color=ink,sz=8):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.05,rounding_size=.55",facecolor=fill,edgecolor=line,linewidth=.8))
    text(x+w/2,y+h/2,t,sz,ha='center',color=color)
def arrow(x1,y1,x2,y2,color=muted):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle='-|>',mutation_scale=9,color=color,linewidth=1.2,shrinkA=0,shrinkB=0))
ax.plot([47.5,47.5],[3.0,40.5],color='#c6d1d5',lw=.8)
text(1,39,'A   Offline · estimate the direction',10,weight='bold')
text(50.0,39,'B   Online · edit after the cue is sampled',10,weight='bold')
text(1,34.4,'Reference thinking trace',8.2,weight='bold')
for x,w,t,c,l,tc in [(1,6,'…',light,edge,ink),(8.2,9,'Wait',goldfill,gold,gold),(18.4,7,'…',light,edge,ink),(26.6,14,'</think>',light,edge,ink)]:
    box(x,28,w,4.4,t,c,l,tc)
text(2,25.1,'Average the close–cue logit margin to the first close.',7.3)
arrow(12.7,22.9,12.7,20.4,gold)
box(1,14.1,39.5,5.6,r'Gradient at the cue’s own $V_{j,\ell}$',goldfill,gold,gold,8.6)
arrow(20.7,13.4,20.7,10.6)
text(1.3,8.2,'Mean within each question;',7.5)
text(1.3,5.5,'equal weight across questions.',7.5)
box(31.5,3.8,12.4,6.5,r'$G_{r,\ell}$',greenfill,teal,teal,11)
text(50.3,34.4,'Generated prefix',8.2,weight='bold')
box(50.5,28,15.5,4.5,'previous',light,edge)
box(69,28,11,4.5,'Wait',goldfill,gold,gold)
box(84.7,28,13.0,4.5,'next token?', 'white',edge,muted)
text(58.25,25.8,r'$p-1$',7.5,ha='center');text(74.5,25.8,r'$p$ (fixed)',7.5,ha='center')
text(91.2,25.8,r'$p+1$',7.5,ha='center')
arrow(80.3,30.2,84.2,30.2)
box(50.5,19.0,15.5,4.5,r'$K_{p-1}$  keep','white',edge)
box(50.5,12.8,15.5,4.9,r'$V_{p-1}$  rotate',greenfill,teal,teal,8.3)
ax.plot([74.5,74.5,67],[24.2,15.3,15.3],color=gold,lw=1.1)
arrow(67.4,15.3,66.3,15.3,gold)
text(76,19.5,'Cue triggers',7.4,color=gold);text(76,16.7,'the write',7.4,color=gold)
ax.plot([43.95,48.7,48.7],[7.05,7.05,15.25],color=teal,lw=1.15)
arrow(48.65,15.25,50.2,15.25,teal)
text(50.5,7.1,r'Attention at $p$ reads the edited memory.',7.6)
text(50.5,3.6,'The next prediction may change.',7.6,weight='bold',color=teal)
fig.savefig(P/'figures/method-framework.pdf',bbox_inches='tight',pad_inches=.04)
