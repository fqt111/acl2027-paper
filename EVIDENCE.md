# Evidence used in the draft

Artifact names below refer to the research project. The paper repository contains aggregate counts; no benchmark questions, raw model traces, credentials, checkpoint weights or machine identifiers are needed to build it.

| Evidence | Research artifact |
|---|---|
| Historical benchmark underlying the 18 retained rows | H800_ROLL32_FULLMATRIX_20261130 / TABLE_SOURCE.json and FINAL_ACCEPTANCE.json |
| Same-host Q8 Lin migration, fully paired | H800_ROLL32_FULLMATRIX_20261130 / IDLE_ALLOCATION_20261201; current Q8 Lin table after replacing AIME25: 4,336 same-device, 2,048 relocated |
| Natural insertion, matched suffix readout, exact five events | H139_CONFIRM5_AND_PRETOKEN_BRIDGE_20261118 / FINAL_REPORT |
| Frozen cue IDs, width ablation, baseline frequency | H139_PREVALUE_CUE_457_SWEEP_20261123 / RESULT.json; H139_PREVALUE_CUE_PRUNING_20261123 / CUE_COVERAGE.json |
| Profile members and exclusion for missing natural close | H139_G_GLOBAL_FULLCLOSE_FULL20_20261112 / ROOT_COMMON11_TRUE_CLOSE_PROFILE_ELIGIBILITY_FROZEN.json |
| Layer directions and deployed math | H139_UNIFORM_G_FULL20_AFTER_CONTROL_20261113 / PROFILE_ACCEPTANCE.json; h800_roll32_20261129 / interventions.py; h139_prevalue_cue_457_v1_20261123 / qualified_native_math.py and paged_value.py |
| Independent repeat protocol and verified counts | H800_AIME25_REPEAT_20261201; sole source for the current DS7 and Q8 AIME25 rows (240 per arm) |
| Historical NoWait / SEAL incl. incomplete QwQ | H139_UNIFIED_STEERBENCH_4X20_20261125 / STATUS.json; H800_OFFICIAL_ALIGNMENT_20261126 / OLD_FINAL_DRAIN.json |
| Rolling NoWait and SEAL baseline protocol, source and tokenizer checks | H800_NOWAIT_SEAL_ROLL32_20261201 / PROTOCOL.json, AUTHOR_SEAL.json, BIAS_CONTRACT_139.json and BIAS_CONTRACT_85.json |
| Active 20-row controls and aggregate audit after the two AIME25 replacements | H800_FULL20_AIME25_REPLACED_20261201 / TABLE_SOURCE.json and FINAL_ACCEPTANCE.json |
| Seed-matched NoWait and SEAL replacement and final five-method main table | H800_NOWAIT_SEAL_AIME25_REPLACEMENT_20261201 / TABLE.json, selected_seed_sets and paired source receipts |
| Recurrent confirmation / current-value bridge and 29-question common-suffix comparison | H139_REFLECTION_CUES_PRELIMINARY_PAPER_20261118 and H139_FIXED_B_PROBABILITY_CROSSCHECK_20261118 |
| Prior natural current vs predecessor comparison, same supported vocabulary and directions | H139_RECURRENT_INSERTION_LOCATION_AND_PRETOKEN_20261118 / NATURAL_SCIENCE3072 |
| Offline bank reconstruction, genuine matched-prefix checking and Q8 ReBalance repetition | H800_PROFILE_REBALANCE_AUDIT_20261201 / PROFILE_TO_BANK.json, FIXED_PATH_RESULTS.json, RB_RESIDUAL_ORDER.json and Q8_REPETITION.json |

The development sign-control comparison uses the current-value intervention in H139_FINALG_DIRECTION_SIGN768_20261117 / FINAL_SCIENCE768. It predates selection of the six deployment IDs.

## Framework figure and procedure

Panel A illustrates the cache-matched profile with two real fragments of completed DS7 teacher traces (reference ordinals 0 and 2). The native token for space + Wait is 13824. It follows the period at position 339 in the first trace and the question mark at position 892 in the second. Only the preceding cache value is profiled. Panel B is an illustration of a single controlled attention read. Each pair of bars shows two components of the value or readout on the same linear scale. The edited position and the pooled other values receive equal shares. The other group has mean (2,4); rotating (10,0) to (8,6) preserves norm 10 and moves the read from (6,2) to (5,5). These numbers illustrate the operator and do not estimate a model's typical attention weights. [Source fragments and illustrative values](data/figure1_overview.json) · [Vector drawing and arithmetic checks](scripts/method_figure.py). Design references include [Vaswani et al., Fig. 2](https://arxiv.org/pdf/1706.03762#page=4) and [Belitsky et al., Fig. 1](https://arxiv.org/pdf/2507.08799#page=2).

The aligned-cache directions and 8B corrected controls are separate new experiments in H800_PRECACHE20_20261201. The selected original G table is unchanged. RB_PUBLISHED_VECTORS.json verifies the three public vector files directly against their deployed plans; the 8B weight remains a reconstruction.

## Cache-matched width selection

The frequency ordering is shared across checkpoints. D2–D5 use the first two through five entries in that ordering; the earlier four-ID cue-site control used two variants each of Wait and But. The project receipts H800_PREDECESSOR_WIDTH_20261201 and H800_DWIDTH_SELECTION_20261201 distinguish the five settings used to choose the width from the fifteen additional settings. The latter project's SELECTION_PROTOCOL.json fixes the common ranking before the remaining width results and the additional fifteen settings became available. The two tables keep their original input, seed, checkpoint, physical-device and first-score provenance.


Two DS1.5B pilot shards in the D4 extension stopped before any natural request. On diagnostic replay, six first-edit observations (three distinct operand sets) exceeded the original 0.002 relative L2 threshold against an unrounded FP64 reference. Independently rounding the ideal values to the nearest BF16 gave the observed stored arrays bit for bit in all 128 pilot checks. For the three distinct flagged sets, evaluating the specified operator again on the original physical GPUs also reproduced every output bit. The unrounded discrepancies are retained. Continuation recognized only the evidenced pilot IDs with their exact inputs, output, device, seed, first action and bank. The scientific update, sampling and grading paths were unchanged; no natural request was rerun. The [supplemental execution binding](data/selected-pilot-binding.json) identifies the original and resumed pilot witnesses for the final paired table.
