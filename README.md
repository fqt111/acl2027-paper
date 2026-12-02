# Steering Reasoning After a Model Signals Reflection

Anonymous ACL-style research draft. Build with **latexmk -pdf main.tex**. The official ACL style files are kept in the repository. The current manuscript, the experiment decisions and the derived benchmark counts are versioned together.

## Compiling in Overleaf

Use the repository root as the project and select **main.tex** as the main document and **pdfLaTeX** as the compiler. The bibliography uses BibTeX with the included **custom.bib** and **acl_natbib.bst**. The chapter sources in **sections/**, the LaTeX table in **tables/**, the vector figure in **figures/**, and **acl.sty** are all tracked. A fresh clone can compile directly; Python is only needed to regenerate the table or figure after changing its data.

## Files

- [Compiled paper](main.pdf), [LaTeX source](main.tex) and [sections](sections).
- [Current ablation design for author review (Chinese)](ABLATION_DESIGN_FOR_REVIEW.md).
- [Location-matched 20-cell experiment and repaired Qwen3-8B ReBalance protocol (Chinese)](PRECACHE20_AND_RB_REPAIR.md).
- [Profile/decode and ReBalance implementation audit (Chinese)](PROFILE_AND_REBALANCE_AUDIT.md).
- [Earlier candidate baselines and datasets (deferred)](PROPOSED_BENCHMARKS_AND_ABLATIONS.md).
- [Historical comparison of the six-cue method across protocols (Chinese)](TOP6_HISTORY_AUDIT.md).
- [Earlier evidence and benchmark scope (Chinese)](EXPERIMENT_REVIEW.md).
- [Four-cue main results](data/selected-width.json) and [common baseline and comparator counts](data/benchmark.json). Run **python3 scripts/results_table.py** to rebuild the table. Run **python3 scripts/preliminary_figure.py** to regenerate the insertion plots; **python3 scripts/method_figure.py** rebuilds the framework diagram. The vector figures are included for Overleaf.
- [Evidence provenance](EVIDENCE.md). Only aggregate study values and their provenance are included here.

The NoWait and SEAL columns now cover all 20 settings. The DS7 and Qwen3-8B AIME25 rows use the replacement eight-seed set and its paired baselines. Every row uses eight samples per question.

The trigger-width rule and evaluation membership are documented with the ablations. See [the editorial reading guide](READING_GUIDE.md) for the recent ACL main-conference papers and related work used in the revision.

[Three-cell paired eight-draw replication](data/d4-three-cell-replication.json). Both rounds and the within-cell best-of-two sensitivity are reported in the appendix.
