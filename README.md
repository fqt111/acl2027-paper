# Shortening Reasoning by Editing the Cached Values of Tokens Preceding Reflection Cues

Anonymous ACL-style research draft. Build with **latexmk -pdf main.tex**. The official ACL style files are kept in the repository. The current manuscript, the experiment decisions and the derived benchmark counts are versioned together.

## Compiling in Overleaf

Use the repository root as the project and select **main.tex** as the main document and **pdfLaTeX** as the compiler. The bibliography uses BibTeX with the included **custom.bib** and **acl_natbib.bst**. The chapter sources in **sections/**, the LaTeX table in **tables/**, the vector figure in **figures/**, and **acl.sty** are all tracked. A fresh clone can compile directly; Python is only needed to regenerate the table or figure after changing its data.

## Files

- [Compiled paper](main.pdf), [LaTeX source](main.tex) and [sections](sections).
- [Ablation design and publication status (Chinese)](ABLATION_DESIGN_FOR_REVIEW.md). The completed 64-question, four-draw MATH **development pilot** is reported in the [appendix](sections/development-pilot.tex), with [paired outcomes](data/d4-mechanism-pairs.json.gz) and [arm summaries](data/d4-mechanism.json). Run **python3 scripts/import_mechanism.py** to regenerate its two pilot tables.
- The [benchmark-scale recipient and direction ablation](sections/native-ablation.tex) covers full MATH500 and AIME24 on DS7 and Qwen3-8B with eight draws per question. Its [table layout](tables/d4-formal-mechanism-layout.tex) is enabled when all four verified result rows are available in `tables/d4-formal-mechanism-rows.tex`. The formal study uses its own within-setting paired baselines and has a separate conditional appendix table for verified outcomes.
- [Location-matched 20-cell experiment and repaired Qwen3-8B ReBalance protocol (Chinese)](PRECACHE20_AND_RB_REPAIR.md).
- [Profile/decode and ReBalance implementation audit (Chinese)](PROFILE_AND_REBALANCE_AUDIT.md).
- [Historical list of candidate baselines, datasets and ablations](PROPOSED_BENCHMARKS_AND_ABLATIONS.md).
- [Historical comparison of the six-cue method across protocols (Chinese)](TOP6_HISTORY_AUDIT.md).
- [Earlier evidence and benchmark scope (Chinese)](EXPERIMENT_REVIEW.md).
- [Four-cue width study](data/selected-width.json), [selected paired D4 rows](data/d4-three-cell-replication.json) and [comparator counts](data/benchmark.json). Run **python3 scripts/results_table.py** to rebuild the table. Run **python3 scripts/preliminary_figure.py** to regenerate the insertion plots; **python3 scripts/method_figure.py** rebuilds the framework diagram. The vector figures are included for Overleaf.
- [Evidence provenance](EVIDENCE.md). The development pilot includes per-question and per-seed outcomes with provenance.

D4, Lin-adaptive, NoWait and SEAL each cover 20 settings. ReBalance covers the 15 settings with published directions. Each method is compared with its own paired baseline. Every benchmark setting uses eight samples per question.

The current main table reports D4, chosen in the earlier five-setting width study. The next experiment evaluates D2–D5 on all twenty settings with two independent sets of eight draws per question. The five arms, including the shared within-round B, require 255,360 logical outputs. Existing records cover 71,824 and the plan calls for 183,536 additional outputs. Each width keeps one complete paired round per setting. The study then selects a single width across all twenty settings. Both original rounds and comparisons using the same seeds across widths will be reported. The full-matrix selection is pending. [Selection rule and budget](DWIDTH_FULL20_TWO_ROUND.md)

After width selection, the benchmark-scale recipient and direction ablations will be checked for coverage at the selected width and completed where needed. The existing four-setting ablation reports D4. [Ablation plan and results](ABLATION_DESIGN_FOR_REVIEW.md)

See [the editorial reading guide](READING_GUIDE.md) for the recent ACL main-conference papers and related work used in the revision.

[Three-cell paired eight-draw replication](data/d4-three-cell-replication.json). The main table uses the selected D4 pair for each of the three settings. The archived source retains both draws.

Formal MATH500/AIME24 eight-sample ablations: [verified four-setting totals](data/d4-formal-mechanism.json) and [paired observations](data/d4-formal-mechanism-pairs.json.gz). Run **python3 scripts/import_full_mechanism.py** to regenerate the tables.

[Method framework (editable SVG)](figures/method-framework.svg) follows the same predecessor key through two measured attention reads. [The reference prefix and frozen head direction](data/figure1-read-example.json) reproduce the two weights and the controlled head-output changes.


The opening observation and matched-boundary comparisons can be rebuilt from the included per-draw counts and fixed-suffix summaries. Run the checks and render both vector plots with Python, NumPy and Matplotlib.

    python3 scripts/check_cue_boundaries.py
    python3 scripts/cue_counts_figure.py
    python3 scripts/boundary_probe_figure.py

The four curves in each Figure 1 panel give mean complete response length at eight within-problem cue-count ranks for R1-Distill 1.5B, R1-Distill 7B, Qwen3-8B and QwQ-32B. The four panels cover MATH500, AIME24, AIME25 and GPQA-Diamond. The main benchmark still uses its paired seed and first-grade records.

[中文前置研究与完整分母说明](PRELIMINARY_BOUNDARY_STUDY_ZH.md) 包含同题八答观察图、插句位置图、注意力对照和五个相同入口的确认与前驱 D4 比较。

The complete [two-draw width matrix](data/width-matrix.json) selects **D4** as the common width. [Fixed shared-first-draw comparisons](tables/width-common-draw.tex) accompany the selected-draw table. The existing four-cue mechanism evidence is attributed to D4.
