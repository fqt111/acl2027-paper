# D4 recipient and direction controls

The files in this directory are the operator sources used for the four-arm experiment. The active vLLM worker calls `install` at each selected layer with the same frozen cue-specific bank. The previous-value condition invokes the benchmark cache operator, the current-value condition modifies the V slice of the fused QKV projection, and the random condition calls `rotate_random` at the predecessor. `random_bank` derives a CPU generator seed from the model, cue ID and layer, independently of the decoding RNG.

[Question identifiers and split](../../data/d4-mechanism-roster.json) · [Paired outcomes](../../data/d4-mechanism-pairs.json.gz) · [Table generator](../../scripts/import_mechanism.py).
