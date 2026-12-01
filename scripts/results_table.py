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

if selected:
    # Keep the two device-pairing strata identifiable even when one cell has no such pairs.
    device = [r'\begin{table*}[t]\centering\normalsize',
              r'\begin{tabular}{llrrrrrr}\toprule',
              r'&&\multicolumn{3}{c}{Same GPU group}&\multicolumn{3}{c}{Other H800 group on same host}\\',
              r'\cmidrule(lr){3-5}\cmidrule(l){6-8}',
              r'Checkpoint & Task & Pairs & $\Delta A$ & $C$ & Pairs & $\Delta A$ & $C$\\\midrule']
    totals = {name: [0, 0, 0, 0] for name in ('same_gpu', 'other_gpu_same_host')}

    def device_metrics(n, correct_diff, tokens, base_tokens):
        if not n:
            return ['0', '---', '---']
        return [f'{n:,}', f'{100*correct_diff/n:+.2f}'.replace('-', r'\textminus{}'),
                f'{100*(1-tokens/base_tokens):.2f}'.replace('-', r'\textminus{}')]

    for model, model_label in models:
        for j,(task, task_label) in enumerate(tasks):
            cell = selected['cells'][model+'.'+task]
            columns = [model_label if j == 0 else '', task_label]
            assert sum(s['n'] for s in cell['device_strata'].values()) == cell['n']
            for name in totals:
                st = cell['device_strata'].get(name)
                counts = ([st['n'],st['correct']-st['baseline_correct'],st['total_tokens'],st['baseline_tokens']]
                          if st else [0,0,0,0])
                columns.extend(device_metrics(*counts))
                totals[name] = [a+b for a,b in zip(totals[name],counts)]
            device.append(' & '.join(columns)+r'\\')
        device.append(r'\midrule')
    pooled = ['All', '']
    for counts in totals.values():
        pooled.extend(device_metrics(*counts))
    device.extend([' & '.join(pooled)+r'\\',r'\bottomrule\end{tabular}',
                   r'\caption{Device pairing for the cache-matched main method. Both strata preserve the checkpoint, host, question, prompt IDs, seed and scoring rule. $\Delta A$ is the accuracy change in points and $C$ is token compression in percent, each against its paired baseline. The strata contain different samples.}\label{tab:device-pairing}\end{table*}'])
    (P/'tables/device-pairing.tex').write_text('\n'.join(device)+'\n')
