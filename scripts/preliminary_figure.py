"""Natural-generation policies (A/B) and probability on a common continuation (C)."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.size':8,'font.family':'DejaVu Sans','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,3,figsize=(7.05,2.08),gridspec_kw={'width_ratios':[1,1,1.25]})
panels=[
('A   Total output cost','Compression (%)',['Cue','Ord.','LF'],[23.90,18.13,-7.30],[12.86,15.13,1.40],(-12,29)),
('B   Final answer','Accuracy change (pp)',['Cue','Ord.','LF'],[-.78,-6.25,-13.28],[1.56,1.56,-2.34],(-16,6)),
('C   Fixed continuation','Cue-mass reduction (%)',['Cue','Ord.','LF','Prev. V'],[10.70,6.14,3.27,2.34],[9.53,6.02,5.98,2.76],(0,13))]
for ax,(title,ylabel,cats,ds,q,ybounds) in zip(axs,panels):
    x=np.arange(len(cats));width=.36
    for i,(vals,color,label) in enumerate([(ds,'#20788c','DS7'),(q,'#cb7435','Q8')]):
        ax.bar(x+(i-.5)*width,vals,width=width,color=color,label=label,zorder=2)
    ax.set_title(title,loc='left',fontsize=8.5,weight='bold');ax.set_ylabel(ylabel,labelpad=2,fontsize=8)
    ax.axhline(0,linewidth=.6,color='#343434');ax.set_xticks(x,cats);ax.tick_params(labelsize=7,pad=2,length=2)
    ax.set_ylim(*ybounds);ax.set_axisbelow(True);ax.yaxis.grid(True,color='#dddddd',linewidth=.5)
fig.legend(*axs[0].get_legend_handles_labels(),ncol=2,loc='lower center',frameon=False,fontsize=7.5)
fig.subplots_adjust(left=.067,right=.985,top=.84,bottom=.30,wspace=.56)
fig.savefig(P/'figures/confirmation.pdf',bbox_inches='tight',pad_inches=.035)
