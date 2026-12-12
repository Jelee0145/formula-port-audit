**English** · [简体中文](PROJECT_PLAN.zh-CN.md)

# Formula Port Audit · Project plan

Version 1.0, December 12, 2026 (Beijing time). This document records the original v0.1 plan for the SubQ Contextmaxxing Competition. The [current README](../README.md) covers the released implementation, which now opens in English.

## 1. Question

How can a student or engineer port a textbook Transformer to PyTorch without silently changing its mathematics? A working implementation can still reverse a mask, normalize twice or dilute a loss with padding.

A correct finding often requires a source definition, target convention and trigger scattered across chapters. Test whether giving Savant the entire relevant pack in a single request helps it recover dependencies that iterative search misses. A mask demo alone cannot establish that advantage.

## 2. First experience

1. Pick a fixed migration. Show source, target and the equivalence requirement without revealing the expected pitfalls. Keep code and anchors original. The initial plan called for Chinese UI.
2. Choose full context or iterative retrieval. Report actual input usage, timing and evidence, displaying missing usage as unknown. Label offline examples clearly.
3. Distinguish equivalent rewrites, behavior changes and insufficient evidence. Map citations to original lines and passage order.
4. Run a fixed counterexample showing both implementations, a reference fix and numerical error. Never execute generated code.
5. Compare findings and verified evidence side by side. Keep one workspace without accounts, arbitrary PDFs, payments, global search or a knowledge graph.

Start with an asymmetric Transformer mask (M01), logits versus probabilities (M02), and padding invariance (M03). Combine related mechanisms in a pipeline case and retain an equivalent control.

## 3. Data and implementation

- Pin D2L and PyTorch materials. Record source IDs, titles, versions, links, hashes, licenses and ranges. Check permissions before fetching. D2L prose uses CC BY-SA 4.0 with separate code terms. Keep private projects, conversations, unrelated filler and whole third-party PDFs out.
- Use a local Python/FastAPI service, strict Pydantic schemas and a browser client. Keep the SubQ credential server-side and show failure states clearly. Distinguish sample, mock and live results.
- Give the same Savant model a BM25 index of titles, text and terminology plus iterative lookups. Publish input bounds and cumulative usage. Avoid presenting a fixed top-five baseline as conclusive evidence.
- Return mode, case ID, findings and metrics. Each finding carries a verdict, trigger, impact, recommendation and evidence with source, anchor and quote. Resolve references locally. Exclude failed verification from hits.
- Run only registered, deterministic checks offline. Label mathematical simulations explicitly. Keep application code, UI, corpus, evaluation and tests separate. Archive only sanitized reports.

## 4. Release checks

| Stage | Evidence required |
|---|---|
| Prototype | Working examples and probes, both modes, verified quotes, missing-key and API failure handling |
| Live integration | With authorization, record model, date, usage, time and verified sources. Otherwise mark live testing pending |
| Evaluation | Freeze cases, controls and sources. Compare recall, false positives, citation accuracy, repairs, latency and tokens. Seek meaningful gains on at least two combined cases without trading accuracy for recall |
| Publication | Obtain authorization before public release. Explain Savant, setup, attribution and measured results. Prepare a short demo, public X post with repository, @subquadratic, #BuiltWithSavant and #contest, then complete the entry form |

The [observed results](../eval/RESULTS.md) showed a confirmation gap on one case. The broader target remains unproven.

## 5. Original schedule (Beijing)

- December 12 evening — create the private GitHub repository, build one complete path and run offline checks.
- December 13 — verify API access and budget, expand sources, freeze controls and run paired comparisons.
- December 14–15 — review cases, licenses and links, prepare the demo and release documentation.
- December 16, 15:59 — planned deadline with a three-hour buffer.

## 6. Decisions at kickoff

The planned repository was Jelee0145/formula-port-audit. GPT-6.3 Astra was assigned development and SubQ Savant 1.4 the in-product audit. Initial assumptions included private development, fixed D2L/PyTorch sources and iterative retrieval. Verify account limits, request feasibility, usage, latency and long-context value empirically.

Exclude screenplay tasks, generic textbook Q&A, random padding to reach four million tokens and model-generated gold labels. Registration, posting, submission, public deployment and credit purchases require separate authorization.

[Competition rules](https://subq.ai/contextmax/rules) · [Responses API](https://docs.subq.ai/endpoints/responses-api/) · [Models](https://docs.subq.ai/using-the-api/models/) · [D2L](https://d2l.ai/) · [Transformer](https://docs.pytorch.org/docs/stable/generated/torch.nn.Transformer.html) · [CrossEntropyLoss](https://docs.pytorch.org/docs/stable/generated/torch.nn.CrossEntropyLoss.html)
