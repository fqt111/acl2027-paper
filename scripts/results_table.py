"""Render paired point estimates from verified counts."""
import json
from pathlib import Path
P=Path(__file__).resolve().parents[1]
data=json.loads((P/'data/benchmark.json').read_text())['rows']
selected_path=P/'data/selected-width.json'
selected=json.loads(selected_path.read_text()) if selected_path.is_file() else None
models=[('ds15','R1-Distill 1.5B'),('ds7','R1-Distill 7B'),('q8','Qwen3-8B'),('qwq32','QwQ-32B')]
tasks=[('aime24','AIME24'),('aime25','AIME25'),('amc','AMC23'),('math500','MATH500'),('gpqa','GPQA-D')]
s=[r'''\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}llrrrrrrrrrr@{}}
\toprule
&&\multicolumn{2}{c}{Baseline}&\multicolumn{2}{c}{G}&\multicolumn{2}{c}{Lin}&\multicolumn{2}{c}{NoWait}&\multicolumn{2}{c}{SEAL}\\
\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}\cmidrule(lr){9-10}\cmidrule(l){11-12}
Model & Task & Acc. & Tokens & $\Delta A$ & $C$ & $\Delta A$ & $C$ & $\Delta A$ & $C$ & $\Delta A$ & $C$\\
\midrule''']
if selected:
    s[0]=s[0].replace('{c}{G}', '{c}{D'+str(selected['width'])+'}')
for ix,(m,name) in enumerate(models):
    if ix:s.append(r'\midrule')
    for j,(t,task) in enumerate(tasks):
        row=data[m+'.'+t];b=row['B']
        if t=='aime25' and m in ('ds7','q8'):task+=r'$^{*}$'
        cols=[name if j==0 else '',task,f"{100*b['correct']/b['n']:.2f}",f"{b['total_tokens']/b['n']:,.0f}"]
        for method in ('G','Lin','NoWait','SEAL'):
            if method not in row:
                cols.append(r'\multicolumn{2}{c}{---}');continue
            x=selected['cells'][m+'.'+t] if selected and method=='G' else row[method];assert x['n']==b['n']
            delta=100*(x['correct']-b['correct'])/x['n'];comp=100*(1-x['total_tokens']/b['total_tokens'])
            better=100*(b['total_tokens']-x['total_tokens'])>=15*b['total_tokens'] and 100*(x['correct']-b['correct'])>=-2*x['n']
            for value in (f'{delta:+.2f}',f'{comp:.2f}'):
                shown=value.replace('-',r'\textminus{}')
                cols.append(r'\textbf{'+shown+'}' if better else shown)
        s.append(' & '.join(cols)+r'\\')
s += [r'\bottomrule',r'\end{tabular*}']
(P/'tables/benchmark.tex').write_text('\n'.join(s)+'\n')
