"""Within-question ordering of the eight native baseline draws."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from figure_style import set_paper_type

ROOT = Path(__file__).resolve().parents[1]

def render():
    set_paper_type()
    results = json.loads((ROOT / 'data/cue-boundaries.json').read_text())['rank_series']
    fig, axes = plt.subplots(1, 2, figsize=(3.25, 1.73), sharex=True)
    fig.subplots_adjust(left=.13, right=.97, top=.79, bottom=.25, wspace=.42)
    style = dict(ds7=('#08746d', 'o', '-'), q8=('#985214', 's', '--'))
    for ax, (task, title, ticks) in zip(axes, [('math500','MATH500',[0,4,8]),('aime24','AIME24',[0,10,20])]):
        ax.set_title(title, fontsize=9.6, pad=3, fontweight='bold')
        for model, (color, marker, ls) in style.items():
            vals = results[f'{model}.{task}']['mean_generated_tokens']
            ax.plot(range(1,9), [z/1000 for z in vals], color=color, marker=marker, ls=ls, lw=1.35, ms=2.6, label='DS7' if model=='ds7' else 'Qwen3-8B')
        ax.set_ylim(0, ticks[-1]*1.1)
        ax.set_yticks(ticks)
        ax.set_xticks([1,4,8]); ax.set_xlim(.65,8.35)
        ax.spines[['right','top']].set_visible(False)
        ax.tick_params(labelsize=8, direction='out', width=.55, length=2, pad=2)
        ax.grid(axis='y',color='#d7dddd',linewidth=.48,zorder=0)
    fig.text(.53,.037,'Cue-count rank within the same problem',ha='center',fontsize=8.5)
    fig.text(.012,.52,'Tokens (thousands)',rotation=90,ha='left',va='center',fontsize=8.3)
    handles, labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.53,1.04),ncol=2,frameon=False,fontsize=8.4,handlelength=2.1,columnspacing=1.1)
    fig.savefig(ROOT/'figures/cue-count-length.pdf',metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(ROOT/'figures/cue-count-length.png', dpi=220, facecolor='white')
    plt.close(fig)
if __name__=='__main__':render()
