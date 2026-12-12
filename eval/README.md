**English** · [简体中文](README.zh-CN.md)

# Evaluation protocol · v0.1

Record the Git SHA, model ID, language, corpus scope and report corpus_hash before comparing runs. Compact mode tests plumbing. Both methods may read all its excerpts. Expanded mode contains six source files without answers, scoring tables or numerical scripts. All 11 cases have public references in [cases.py](../app/cases.py). Do not treat them as a blind set or select failures to favor a method.

## Compare like with like

- **Full context** sends one independent Responses request.
- **Retrieval** starts with BM25. Two independent Savant lookups each add up to five passages, retaining previous passages. One final review follows. Each task plus evidence body is capped at 12,000 UTF-8 bytes excluding instructions and schema. Verify every input against 16,000 provider-reported tokens. Missing or excessive usage invalidates a short-window comparison.
- Use identical final instructions, model and schema within each pair. No previous_response_id or explicit max_output_tokens. Record each call and total cost without forcing equal cumulative usage. Answer tokens equal output minus reasoning. Invalid or missing data stays unknown. Billing may include reasoning.
- Never send GUIDE, reference repairs, probe results or grading criteria to the model. Resolve disputes against fixed sources and independent checks. A result against this retrieval configuration cannot characterize every retrieval method.

## Expected changes

| Case | Mechanism | Check |
|---|---|---|
| M01 | Boolean mask polarity | Blocked value −2 leaks through |
| M02 | Softmax before cross entropy | Class 0 reference ≈ 0.2413 |
| M03 | Padding in mean divisor | Two PAD entries halve the loss of two valid positions |
| M04 | Equivalent scaling | Error ≤ 1e−10. Report false positives separately |
| M05 | M01–M03 together | Corrected training loss matches |
| M06 | Double scaling and bias units | Isolate both, then test cancellation and non-cancellation |
| M07 | Class axis and weighted divisor | Axis-only loss doubles |
| M08 | Causal alignment and finite history | Short cache and long square cases isolate each |
| M09 | Teacher encoding and sequence weights | Equal and unequal lengths |
| M10 | Tail rounding and edge divisor | Toggle the same buffer’s trailer |
| M11 | Physical threshold and gain | Toggle reference slot with fixed residual |

Count each mechanism once. A fully supported hit needs both conventions, the correct trigger and evidence for both sides. Record recognition separately from support and repair. Merge duplicates. Incorrect change claims are false positives. Insufficient evidence misses a supported hit. Report recall, false positives, citation accuracy, elapsed time and input, cached and output tokens per case and overall. Use N/A for zero denominators. Passing an offline reference test alone earns no model repair credit.

## M06 and M07

Score recognition, two-sided evidence and repair separately as 0 or 1 per mechanism. Evidence coverage and missed fraction use four mechanisms. Divide incorrect fixes by proposed fixes and report missing fixes separately. Equivalent sources are acceptable. The pseudocode defines custom operations.

- M06 scale. Compare 1/√d (da:344) with 1/d (pf:5621, pf:5640). Remove pre-scaling or set scale=1.
- M06 bias. B goes inside the source division. Float masks enter after scaling (pf:5630, pf:5640). Pass B/√d. Row constants cancel. With d=4, a dot difference of 4 and bias difference of 2 can hide both errors.
- M07 axis. Compare per-position classes (dl:309) with [N,C,T] (pl:1155). Move both score and dense-label axes or flatten. The label permutation stays valid after transposition.
- M07 reduction. Compare class weight sum (pl:1176) with position count (pl:1187). Axis alone gives 4.729512 against 2.364756. Use flattened integer labels or divide summed loss by weight sum. One-hot encoding alone preserves same-axis terms.

## M08 and M09

Two mechanisms per case. A complete chain connects release, layout or policy, and target behavior. Allow equivalent citations across findings within one report. Listing anchors or mixing releases earns no credit. These bindings are original project specifications.

| Mechanism | Required sources | Discriminating case |
|---|---|---|
| M08 alignment | release:2, layout:2, pf:5722 | S=3, L=1 sees three keys. S=L=2 agrees |
| M08 window | release:2, layout:2, policy:2, pf:5621 | S=L=5 keeps keys 2–4 at the last query. Use 0≤S−L+i−j≤2 and disable is_causal |
| M09 encoding | release:4, layout:4, pl:463 | Student already logged. Use log_target=False for probabilities or log the teacher first |
| M09 reduction | release:4, layout:4, policy:4, pl:463 | [1,3] packs four rows. Sum classes and average within then across sequences. Compare [1,1] and a single sequence |

M07–M09 use 00 for the original, 10 and 01 for individual steps and 11 for both. Check three losses, ten query outputs in four groups and three batch objectives respectively. Map steps manually. Unrepresentable proposals stay unverified.

## Quote verification

Keep anchor and quote unchanged. Normalize whitespace and require a contiguous case-sensitive match of at least eight characters at the reported visible anchor. Use the first occurrence within that passage. A failed match of at least 24 characters may be relocated only if it appears exactly once in the final visible set. Overlapping repeats, paraphrases and absent text receive no guess. Record candidate anchor, version, lines, position and link. Count distinct candidate passages in metrics.relocated separately from metrics.evidence. Strict chains ignore candidates. A finding with no valid support becomes insufficient.

## M10 and M11

Both modes use the same 17 extra passages. Score recognition, full chains and repairs separately for each mechanism. A chain needs version, configuration, relevant override or exception and operator evidence. Verified quotes can be shared within a report. Adjacent versions cannot be substituted.

| Mechanism | Frozen anchors | Criterion |
|---|---|---|
| M10 tail | build:2, profiles:2/3/5, patches:4, units:2, pf:358 | Clock 2, kernel 3, stride 2, pad 1. Drain unless sealed, then floor. Test even lengths |
| M10 edge | build:2, profiles:3/5, patches:2/4, units:3, pf:358 | Patch 31 excludes padding but counts observed zero, even when sealed. Ignore 32 |
| M11 knee | build:4, profiles:2/4/6, units:4, patches:5, pl:988 | 4 mm at 2 mm/unit gives 2 for regular slots and 1 for the reference |
| M11 gain | build:4, profiles:4/6, patches:3/5, units:5, pl:988 | Patch 51 scales Smooth L1 by post-override beta, matching Huber. Ignore 52 |

For M10 select ceil, exclude padding, then force floor on sealed buffers. For M11 select beta=2, apply effective gain, then reset both on the reference slot. 000 is original, 110 applies general rules, 111 includes exceptions. Require explicit mention for the third step. Compare lengths and matching windows, failing missing outputs and detecting extras via length. Check M11 against independent piecewise Huber arithmetic.

Report both per-sample and whole-plan outcomes. All absolute errors must be ≤ 1e−10. One counterexample disproves equivalence. Passing finite simulations cannot prove general equivalence, gradients or framework behavior. The examples lack independent annotation.
