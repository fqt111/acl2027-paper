# Steering Reasoning After a Model Signals Reflection

Anonymous ACL-style research draft. Build with **latexmk -pdf main.tex**. The official ACL style files are kept in the repository. The current manuscript, the experiment decisions and the derived benchmark counts are versioned together.

## Compiling in Overleaf

Use the repository root as the project and select **main.tex** as the main document and **pdfLaTeX** as the compiler. The bibliography uses BibTeX with the included **custom.bib** and **acl_natbib.bst**. The chapter sources in **sections/**, the LaTeX table in **tables/**, the vector figure in **figures/**, and **acl.sty** are all tracked. A fresh clone can compile directly; Python is only needed to regenerate the table or figure after changing its data.

## Files

- [Compiled paper](main.pdf), [LaTeX source](main.tex) and [sections](sections).
- [Ablation priorities, design and results (Chinese)](ABLATION_DESIGN_FOR_REVIEW.md), [paired mechanism outcomes](data/d4-mechanism-pairs.json.gz) and [arm summaries](data/d4-mechanism.json). Run **python3 scripts/import_mechanism.py** to regenerate the two ablation tables.
- [Location-matched 20-cell experiment and repaired Qwen3-8B ReBalance protocol (Chinese)](PRECACHE20_AND_RB_REPAIR.md).
- [Profile/decode and ReBalance implementation audit (Chinese)](PROFILE_AND_REBALANCE_AUDIT.md).
- [Earlier candidate baselines and datasets (deferred)](PROPOSED_BENCHMARKS_AND_ABLATIONS.md).
- [Historical comparison of the six-cue method across protocols (Chinese)](TOP6_HISTORY_AUDIT.md).
- [Earlier evidence and benchmark scope (Chinese)](EXPERIMENT_REVIEW.md).
- [Four-cue width study](data/selected-width.json), [selected paired D4 rows](data/d4-three-cell-replication.json) and [comparator counts](data/benchmark.json). Run **python3 scripts/results_table.py** to rebuild the table. Run **python3 scripts/preliminary_figure.py** to regenerate the insertion plots; **python3 scripts/method_figure.py** rebuilds the framework diagram. The vector figures are included for Overleaf.
- [Evidence provenance](EVIDENCE.md). The mechanism study includes per-question and per-seed outcomes with provenance.

D4, Lin-adaptive, NoWait and SEAL each cover 20 settings. ReBalance covers the 15 settings with published directions. Each method is compared with its own paired baseline. Every benchmark setting uses eight samples per question.

The trigger-width rule and evaluation membership are documented with the ablations. See [the editorial reading guide](READING_GUIDE.md) for the recent ACL main-conference papers and related work used in the revision.

[Three-cell paired eight-draw replication](data/d4-three-cell-replication.json). The main table uses the selected D4 pair for each of the three settings. The archived source retains both draws.
