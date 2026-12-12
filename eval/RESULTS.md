**English** · [简体中文](RESULTS.zh-CN.md)

# Formula Port Audit · Paired Savant results

On December 12, 2026 (UTC), `subq-savant-1.4` confirmed **14 of 15** predefined changes with full context and **12 of 15** with iterative retrieval. The difference came entirely from M11. Retrieval used fewer input tokens on every case.

These are seven paired development observations. The cases and human answers are public. No independent blind evaluation or sponsor certification took place.

## M11 · Which profile controls the threshold?

The fictional Gauge 5.1 [build](../corpus/contracts/build.md#L4) selects [bench](../corpus/contracts/profiles.md#L4), which inherits from lab and switches to physical tolerance. The [sensor conversion](../corpus/contracts/units.md#L4) gives 4 mm ÷ 2 mm per unit = 2. [Patch 51 and the slot override](../corpus/contracts/patches.md) require resolving the reference channel before computing gain.

| Channel | Effective threshold | Gain |
|---|---:|---:|
| Regular | 2 | 2 |
| Reference (slot 0) | 1 | 1 |

Full context confirmed both regular-channel changes from 594 passages. The proposed fix preserving the exception passed **6/6** numerical checks. We did not adopt a separate suggestion to edit the source specification.

The retrieval audit saw 15 passages in its final review. It identified the reference channel and proposed a conditional fix that also passed **6/6** when physical tolerance was assumed. It could not confirm that bench selected that branch, so it earned **0/2** confirmations. A single pair cannot distinguish retrieval misses, reading errors and sampling variation.

For M10 and M11 together, all quotes matched (23/23 full, 24/24 retrieval). Complete evidence chains scored 1/4 and 0/4 under the [frozen rubric](README.md). Full context missed pl:988 on M11. Neither case had relocation candidates. Quote accuracy, confirmed changes and repair correctness are separate measures.

## Results

Each pair reads **full context / iterative retrieval**. Counts measure explicit recognition, scored separately from evidence completeness. Times come from the application. Token counts add input and non-reasoning output across all calls, including retrieval lookups.

| Case (expected changes) | Passages | Confirmed | Seconds | Tokens excluding reasoning |
|---|---:|---:|---:|---:|
| M05 Training pipeline (3) | 577 | 3 / 3 | 237.47 / 144.43 | 132225 / 9014 |
| M06 Relative bias (2) | 577 | 2 / 2 | 72.32 / 80.21 | 131720 / 8129 |
| M07 Sequence classification (2) | 577 | 1 / 1 | 61.04 / 145.66 | 131591 / 8704 |
| M08 Decoder cache (2) | 589 | 2 / 2 | 187.77 / 51.94 | 132587 / 6943 |
| M09 Distillation (2) | 589 | 2 / 2 | 86.23 / 156.15 | 132041 / 6317 |
| M10 Window aggregation (2) | 594 | 2 / 2 | 151.03 / 80.51 | 132886 / 6355 |
| M11 Sensor loss (2) | 594 | 2 / 0 | 174.45 / 206.86 | 132786 / 5950 |

The [14 sanitized records](results.csv) include hashes, call counts, usage and timings. Sum confirmed and expected separately by mode. Cached tokens are part of input and reasoning is part of output. Failed attempts are excluded, so these totals cannot reconstruct billing.

## M07 · Why a partial fix can increase error

Both reports identified the change in the weighted reduction divisor for probability targets. Neither caught the misplaced class axis, since the time and class dimensions have equal size. We mapped the one-hot branch manually for z=[[3,0],[2,1]], y=[1,0], w=[1,3].

| Operation | Loss |
|---|---:|
| Reference | 2.364756 |
| Original port | 2.626523 |
| Divisor only | 1.313262 |
| Axis only (offline demonstration) | 4.729512 |
| Both | 2.364756 |

The divisor-only repair retains incorrectly normalized contributions. The axis-only repair doubles the reference. Fixed Python arithmetic reproduces these outcomes without executing model code.

## Reproduction limits

Follow the [setup guide](../README.md#quick-start). For a live comparison, select Chinese to match the original report language, prepare expanded mode and configure a key. Run both methods on the same case and save JSON, corpus hashes, per-call usage and failures. Live calls may incur charges.

The development baseline was e5c0a8d with incremental uncommitted changes and no per-run snapshots. M05 used the fourth attempt after timeouts, truncation and schema failures. Only retrieval completed on attempt two. M07 pairs the original retrieval result with a full-context rerun after adding invalid-item isolation for an empty trigger. That rerun had 131,200 cached input tokens. Timing rankings may vary. Manually mapped finite checks cannot establish universal equivalence.
