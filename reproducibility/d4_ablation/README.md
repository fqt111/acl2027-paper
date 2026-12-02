# D4 recipient and direction controls

The files in this directory are the operator sources used for the four-arm experiment. The active vLLM worker calls `install` at each selected layer with the same frozen cue-specific bank. The previous-value condition invokes the benchmark cache operator, the current-value condition modifies the V slice of the fused QKV projection, and the random condition calls `rotate_random` at the predecessor. `random_bank` derives a CPU generator seed from the model, cue ID and layer, independently of the decoding RNG.

[Question identifiers and split](../../data/d4-mechanism-roster.json) · [Paired outcomes](../../data/d4-mechanism-pairs.json.gz) · [Table generator](../../scripts/import_mechanism.py).

## Repeated writes and direct residual additions

At the first eligible cue, the first-only condition records its absolute sequence position on the request. Subsequent eligible positions get no write. Recomputing the first position reinstates its physical V update while preserving its single logical event. The every-cue condition is the D4 operator above.

[readout.py](readout.py) implements the direct attention-sublayer residual control at each cue. It uses the same cue, layers and frozen D4 rotation, projects the attention-weighted counterfactual value change, and adds that vector to the current row's layer output. The control itself does not write into the KV cache. The first native pilot compares the computed weight, the head output, and the projected change with a separate fixed-prefix calculation.

The figure's [342 reference IDs and 128-component head direction](../../data/figure1-read-example.json) and [trace_read.py](trace_read.py) reproduce the two measured reads with a local DS7 checkpoint and compatible Hugging Face Transformers. Run `python3 reproducibility/d4_ablation/trace_read.py --checkpoint <local-checkpoint>`. It runs a CPU BF16 reference prefix with FP64 reductions and ends at the first selected layer.

The [fixed-prefix output check](fixed_prefix.py) uses three BF16 passes per frozen trace, one event, and the following eight reference tokens. The [22 prefixes](../../data/first-cue-fixed-prefixes.json.gz) and [full-vocabulary metric summaries](../../data/first-cue-output-control.json) accompany the appendix. No sampled continuations from this diagnostic enter the accuracy or compression tables.
