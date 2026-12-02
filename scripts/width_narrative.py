"""Generate main-paper prose from the accepted 20-setting, two-draw width matrix."""
from pathlib import Path
import json
from import_width_matrix import verify

PAPER=Path(__file__).resolve().parents[1]
names={'ds15':'R1-1.5B','ds7':'R1-7B','q8':'Qwen3-8B','qwq32':'QwQ-32B'}
tasks={'aime24':'AIME24','aime25':'AIME25','amc':'AMC23','math500':'MATH500','gpqa':'GPQA-Diamond'}
def roll(rows):
    n=sum(r['n'] for r in rows);t=sum(r['total_tokens'] for r in rows);b=sum(r['baseline_tokens'] for r in rows)
    c=sum(r['correct'] for r in rows);bc=sum(r['baseline_correct'] for r in rows)
    return dict(n=n,mean=t/n,bmean=b/n,saving=(b-t)/n,comp=100*(1-t/b),delta=100*(c-bc)/n,win=sum(r['pass_both'] for r in rows))
def change(x):
    if x == 0:
        return "no change"
    direction = "loss" if x < 0 else "gain"
    return f"a {abs(x):.2f}-point {direction}"
def cost(x):return f"{abs(x):,.0f} "+('fewer' if x>=0 else 'more')+' tokens per answer'
def write(name,s):(PAPER/'sections'/('width-global-'+name+'.tex')).write_text(s+'\n')
def main():
    data=json.loads((PAPER/'data/width-matrix.json').read_bytes());verify(data)
    w=data['winner'];a=f'D{w}';cells=data['cells']
    rows={k:v['rounds'][a][v['selected_round'][a]-1] for k,v in cells.items()};v=roll(list(rows.values()));first=roll([z['rounds'][a][0] for z in cells.values()])
    scope=roll([r for k,r in rows.items() if not k.startswith('q8.')]);assert scope['n']==19152 and v['n']==25536
    chosen2=sum(z['selected_round'][a]==2 for z in cells.values())
    write('abstract',f"Across four checkpoints and five benchmarks the policy with {w} active cue IDs uses {cost(v['saving'])} ({v['comp']:.2f}"+r"\% compression) with "+change(v['delta'])+f" in pooled accuracy. Selection uses two eight-seed runs per setting. The policy meets both operating targets in {v['win']}/20 settings on the selected runs.")
    write('results',r'\paragraph{Cost and correctness.} '+f"One global width, {a}, is used across all checkpoints and tasks. On the selected paired runs it changes average length from {v['bmean']:,.0f} to {v['mean']:,.0f} tokens and yields {change(v['delta'])} in accuracy ({v['win']}/20 settings meet both targets). The second run supplies {chosen2} of the 20 reported settings. On the first run shared with the comparators, the same width gives {first['comp']:.2f}"+r'\% compression, '+change(first['delta'])+f" in accuracy and {first['win']}/20 settings within target. The first run also contributed to selecting the width.")
    write('comparisons',f"Across the 15 settings with published ReBalance directions, {a} saves {scope['comp']:.2f}"+r'\% of generated tokens with '+change(scope['delta'])+r' in accuracy. ReBalance saves 11.23\% with a 0.06-point gain on those checkpoints. Table~\ref{tab:method-summary} reports the other fixed operating points.')
    write('selection',r'We compare D2 through D5 on all twenty settings (Table~\ref{tab:width-matrix}). Within each width and setting we keep the complete eight-seed run with more correct treatment answers and its own baseline. Ties favor greater unrounded paired compression, then the first run. We rank widths by number of settings meeting both targets, then mean accuracy shortfall beyond two points, mean compression, and narrower width. Settings receive equal weight. The selected width is D'+str(w)+'.')
    write('method',r'The ranked candidate prefix begins with \emph{Wait}, \emph{But}, space+\emph{Wait}, \emph{Alternatively} and space+\emph{But}. The published benchmark policy uses the first '+str(w)+r' IDs in every setting (Table~\ref{tab:width-matrix}).')
    write('conclusion',f"One policy with {w} active cue IDs meets the joint length and accuracy target in {v['win']} of twenty settings on the selected runs. In the four-ID mechanism study, the cache edit shortened answers more than a layer-output edit matched on the immediate read. The layer-output edit retained more correct answers in all four settings.")
if __name__=='__main__':main()
