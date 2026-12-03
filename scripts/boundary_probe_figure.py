"""Matched next-token comparisons for the development suffixes."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from figure_style import set_paper_type

ROOT=Path(__file__).resolve().parents[1]
def render():
    set_paper_type()
    data=json.loads((ROOT/'data/cue-boundaries.json').read_text())['dev_fixed']
    conditions=[('C_REF5','Confirm at cue'),('C_ORD5','At ordinary word'),('C_NL5','After newline'),('F_REF5','Fact at cue'),('G_PREV5','G at predecessor')]
    fig,ax=plt.subplots(figsize=(3.25,1.87))
    fig.subplots_adjust(left=.39,right=.96,bottom=.23,top=.87)
    for m,color,dy in [('ds7','#08746d',.16),('q8','#ad642a',-.16)]:
        vals=[-data[m]['bins']['boundary'][a]['delta_pp'] for a,_ in conditions]
        positions=np.arange(5)[::-1]+dy
        face = color if m == 'ds7' else '#fff2e1'
        ax.barh(positions, vals, height=.25, facecolor=face, edgecolor=color,
                linewidth=.7 if m == 'q8' else 0,
                label='DS7' if m == 'ds7' else 'Qwen3-8B')
        for y,v in zip(positions,vals):
            ax.text(v+.035,y,f'{v:.2f}',ha='left',va='center',fontsize=7.6)
    ax.set_ylim(-.53,4.58);ax.set_xlim(0,1.78)
    ax.set_yticks(range(5),[b for _,b in conditions[::-1]],fontsize=8.5)
    ax.set_xticks([0,.5,1,1.5],['0','0.5','1.0','1.5'],fontsize=8)
    ax.set_xlabel('Decrease in cue probability (pp)',fontsize=8.7,labelpad=2)
    ax.tick_params(axis='y',length=0,pad=4);ax.tick_params(axis='x',length=2,pad=2)
    ax.spines[['top','right','left']].set_visible(False)
    ax.axvline(0,color='#586065',lw=.65)
    ax.axhline(1.5,color='#d4dddd',lw=.5,xmin=-.05)
    fig.legend(*ax.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.63,1.04),ncol=2,frameon=False,fontsize=8.4,handlelength=1.05,columnspacing=1.1)
    fig.savefig(ROOT/'figures/boundary-probe.pdf',metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(ROOT/'figures/boundary-probe.png', dpi=220, facecolor='white')
    plt.close(fig)
if __name__=='__main__':render()
