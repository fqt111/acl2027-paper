"""The confirmation experiment at the final two-column print width."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
from figure_style import set_paper_type

set_paper_type()
P = Path(__file__).resolve().parents[1]
fig, axes = plt.subplots(1, 3, figsize=(452/72, 143/72),
                         gridspec_kw={'width_ratios': [1, 1, 1.35]})
panels = [
    ('A', 'Token savings', ['Cue','Ord.','LF'], [23.90,18.13,-7.30], [12.86,15.13,1.40], [-10,0,10,20], (-12,28)),
    ('B', 'Accuracy change', ['Cue','Ord.','LF'], [-.78,-6.25,-13.28], [1.56,1.56,-2.34], [-15,-10,-5,0,5], (-16,6)),
    ('C', 'Cue-mass decrease', ['Cue','Ord.','LF','Prev. V'], [10.70,6.14,3.27,2.34], [9.53,6.02,5.98,2.76], [0,5,10], (0,12.5)),
]
for ax,(letter,title,labels,ds,q,ticks,limits) in zip(axes,panels):
    x = np.arange(len(labels))
    ax.bar(x-.18, ds, .34, color='#006752', edgecolor='#004338', linewidth=.55, label='DS7', zorder=3)
    ax.bar(x+.18, q, .34, color='#ead2a0', edgecolor='#645736', linewidth=.65, hatch='//', label='Q8', zorder=3)
    ax.set_title(f'{letter}  {title}', loc='left', fontsize=11.8, fontweight='bold', pad=5)
    ax.set_xticks(x,labels)
    ax.set_yticks(ticks)
    ax.set_ylim(*limits)
    unit = ' pp' if letter=='B' else '%'
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y,_,u=unit: f'{y:g}'.replace('-', '−') + (u if y else '')))
    ax.tick_params(axis='both', length=0, labelsize=10.2, pad=2)
    ax.axhline(0, color='#33413e', lw=.85, zorder=4)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#d5dada',linewidth=.55)
    for spine in ax.spines.values():spine.set_visible(False)
handles,names=axes[0].get_legend_handles_labels()
fig.legend(handles,names,loc='lower center',bbox_to_anchor=(.52,.015),ncol=2,frameon=False,
           fontsize=10.8,handletextpad=.4,columnspacing=1.8,handlelength=1.4,borderpad=0)
fig.subplots_adjust(left=.061,right=.995,top=.81,bottom=.29,wspace=.43)
fig.savefig(P/'figures/confirmation.pdf',metadata={'CreationDate':None,'ModDate':None})
