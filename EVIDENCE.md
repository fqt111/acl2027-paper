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

Panel A follows one emitted token, the predecessor value at one layer and head, and the next prediction. Panel B is a causal-availability diagram for a teacher trace; its cells carry no measured attention magnitude. Panel C plots the first eight coordinates of the full normalized 512-dimensional DS7 layer-17 direction for Wait (ID 14190) from each bank. Coordinates were taken in their native order on a common vertical scale. The model, array key, two source SHA-256 hashes and numbers are in [the figure data](data/figure1_profile_coordinates.json); the reproducible vector drawing is [here](scripts/method_figure.py). All three panels are original. Sources consulted for visual conventions include [Lin, Fig. 1](https://arxiv.org/html/2507.03704), [SEAL, Fig. 4](https://arxiv.org/pdf/2504.07986#page=5), [ReBalance, Fig. 3](https://arxiv.org/pdf/2603.12372#page=5) and [Belitsky et al., Fig. 1](https://arxiv.org/pdf/2507.08799#page=2).

The aligned-cache directions and 8B corrected controls are separate new experiments in H800_PRECACHE20_20261201. The selected original G table is unchanged. RB_PUBLISHED_VECTORS.json verifies the three public vector files directly against their deployed plans; the 8B weight remains a reconstruction.
