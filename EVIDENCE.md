# Evidence used in the draft

Artifact names below refer to the research project. The paper repository contains aggregate counts; no benchmark questions, raw model traces, credentials, checkpoint weights or machine identifiers are needed to build it.

| Evidence | Research artifact |
|---|---|
| Historical benchmark underlying the 18 retained rows | H800_ROLL32_FULLMATRIX_20261130 / TABLE_SOURCE.json and FINAL_ACCEPTANCE.json |
| Same-host Q8 Lin migration, fully paired | H800_ROLL32_FULLMATRIX_20261130 / IDLE_ALLOCATION_20261201; current Q8 Lin table after replacing AIME25: 4,336 same-device, 2,048 relocated |
| Natural insertion, matched suffix readout, exact five events | H139_CONFIRM5_AND_PRETOKEN_BRIDGE_20261118 / FINAL_REPORT |
| Full insertion replication, two checkpoints and two tasks | H800_CONFIRMATION_FULL8_20261202 / PROTOCOL.json, FIXED_PROTOCOL.json and FIXED_BASELINE_{139,85}.json.gz. The 8,480 paired baseline outputs were checked against their raw hashes before determining the fixed-path cohorts. [Replication design](CONFIRMATION_FULL8.md) |
| Frozen cue IDs, width ablation, baseline frequency | H139_PREVALUE_CUE_457_SWEEP_20261123 / RESULT.json; H139_PREVALUE_CUE_PRUNING_20261123 / CUE_COVERAGE.json |
| Profile members and exclusion for missing natural close | H139_G_GLOBAL_FULLCLOSE_FULL20_20261112 / ROOT_COMMON11_TRUE_CLOSE_PROFILE_ELIGIBILITY_FROZEN.json |
| Layer directions and deployed math | H139_UNIFORM_G_FULL20_AFTER_CONTROL_20261113 / PROFILE_ACCEPTANCE.json; h800_roll32_20261129 / interventions.py; h139_prevalue_cue_457_v1_20261123 / qualified_native_math.py and paged_value.py |
| Reference AIME25 replacement | H800_AIME25_REPEAT_20261201 supplies the common comparator draw on DS7 and Q8. The two D4-specific paired-baseline replacements are recorded in data/d4-three-cell-replication.json |
| Historical NoWait / SEAL incl. incomplete QwQ | H139_UNIFIED_STEERBENCH_4X20_20261125 / STATUS.json; H800_OFFICIAL_ALIGNMENT_20261126 / OLD_FINAL_DRAIN.json |
| Rolling NoWait and SEAL baseline protocol, source and tokenizer checks | H800_NOWAIT_SEAL_ROLL32_20261201 / PROTOCOL.json, AUTHOR_SEAL.json, BIAS_CONTRACT_139.json and BIAS_CONTRACT_85.json |
| Active 20-row controls and aggregate audit after the two AIME25 replacements | H800_FULL20_AIME25_REPLACED_20261201 / TABLE_SOURCE.json and FINAL_ACCEPTANCE.json |
| Seed-matched NoWait and SEAL replacement and final five-method main table | H800_NOWAIT_SEAL_AIME25_REPLACEMENT_20261201 / TABLE.json, selected_seed_sets and paired source receipts |
| Recurrent confirmation / current-value bridge and 29-question common-suffix comparison | H139_REFLECTION_CUES_PRELIMINARY_PAPER_20261118 and H139_FIXED_B_PROBABILITY_CROSSCHECK_20261118 |
| Prior natural current vs predecessor comparison, same supported vocabulary and directions | H139_RECURRENT_INSERTION_LOCATION_AND_PRETOKEN_20261118 / NATURAL_SCIENCE3072 |
| Offline bank reconstruction, genuine matched-prefix checking and Q8 ReBalance repetition | H800_PROFILE_REBALANCE_AUDIT_20261201 / PROFILE_TO_BANK.json, FIXED_PATH_RESULTS.json, RB_RESIDUAL_ORDER.json and Q8_REPETITION.json |

The 32-question cross-transfer of values at four text insertions (28 cached positions) is a separate experiment from the five-cue predecessor edit. Its eight transfer contrasts fall within a family of 16 length comparisons, all with adjusted intervals spanning zero. The project receipt is H139_TEXT_VALUE_NATURAL_BRIDGE_20261115/FINAL_SCIENCE1664/ROOT_COMPLETE_NATURAL_VALUE_BRIDGE1664_SCIENTIFIC_RESULT.json. The sphere example opening the introduction is DS7 baseline UID 1680 in H139_CONFIRM5_AND_PRETOKEN_BRIDGE_20261118/BACKGROUND_ORIGINAL_EXAMPLE_RECEIPT.json. The 7,515 tokens count its full answer. The period and cue in the method framework come from a different, fixed reference trajectory. The Qwen3-8B horizontal-line example is the unmodified MATH500 response UID 5184 (result SHA-256 ebfa8581ec6151d86a918727c5ec48f274321aa1bb90c499be8cd16e61c7b772, first-grade SHA-256 462b14cbafcb40d91ee92c77a6548de9e6a0d9072e9751151c76802058c6ac02). The archived window 115 in H139_REFLECTION_LOCATION_SEMANTIC_REVIEW_20261117 contains its local revision from the function’s image to all real numbers. The final answer was 2. These two opening traces illustrate different uses of a cue and do not estimate how often either occurs.

The development sign-control comparison uses the current-value intervention in H139_FINALG_DIRECTION_SIGN768_20261117 / FINAL_SCIENCE768. It predates selection of the six deployment IDs.

## Framework figure and procedure

The method framework anchors the write address to the DS7 teacher trace at reference ordinal 0. The sampled cue at position 340 is the native ID 13824 (space + Wait) and its predecessor at 339 is a period. The attention example holds the reference continuation fixed. In the first selected layer (index 13), head 0 assigns the preceding period weight 0.143608 at the cue and 0.035656 at the following comma. Multiplying by the same BF16 value displacement (norm 4.662766) yields direct head-output changes of norm 0.669610 and 0.166257. The checkpoint activations came from a BF16 CPU reference prefix; weights and the two counterfactual reads were evaluated in FP64. These two rows illustrate the read mechanism on one head. [Figure data](data/figure1_overview.json) · [Vector source](scripts/method_figure.py).

The aligned-cache directions and 8B corrected controls are separate new experiments in H800_PRECACHE20_20261201. The selected original G table is unchanged. RB_PUBLISHED_VECTORS.json verifies the three public vector files directly against their deployed plans; the 8B weight remains a reconstruction.

## Cache-matched width selection

The frequency ordering is shared across checkpoints. D2–D5 use the first two through five entries in that ordering; the earlier four-ID cue-site control used two variants each of Wait and But. The project receipts H800_PREDECESSOR_WIDTH_20261201 and H800_DWIDTH_SELECTION_20261201 distinguish the five settings used to choose the width from the fifteen additional settings. The latter project's SELECTION_PROTOCOL.json fixes the common ranking before the remaining width results and the additional fifteen settings became available. The two tables keep their original input, seed, checkpoint, physical-device and first-score provenance.


Two DS1.5B pilot shards in the D4 extension stopped before any natural request. On diagnostic replay, six first-edit observations (three distinct operand sets) exceeded the original 0.002 relative L2 threshold against an unrounded FP64 reference. Independently rounding the ideal values to the nearest BF16 gave the observed stored arrays bit for bit in all 128 pilot checks. For the three distinct flagged sets, evaluating the specified operator again on the original physical GPUs also reproduced every output bit. The unrounded discrepancies are retained. Continuation recognized only the evidenced pilot IDs with their exact inputs, output, device, seed, first action and bank. The scientific update, sampling and grading paths were unchanged; no natural request was rerun. The [supplemental execution binding](data/selected-pilot-binding.json) identifies the original and resumed pilot witnesses for the final paired table.

The archived raw-logit audit of the row-wise cue maximum uses H800_OBJECTIVE_CUE20_20261202/CALIBRATION_AUDIT.json. Exact token-ID order follows the original max reduction, including ties. [Contrast definitions and evaluation design](OBJECTIVE_ABLATION.md).

The four release snapshots linked in the implementation appendix were checked by SHA-256 against the recorded manifests from both H800 hosts. All 22 safetensor shards and all 20 configuration, index and tokenizer files in those manifests matched. The paper uses its own evaluation prompt and sampling protocol. Project receipts are H800_MANUSCRIPT_TWO_HOUR_REVIEW_20261202/PUBLIC_CHECKPOINT_METADATA.json and PUBLIC_CONFIG_TOKENIZER_CHECK.json.
