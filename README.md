**English** · [简体中文](README.zh-CN.md)

# Formula Port Audit

Does the port preserve the math? Compare textbook formulas with PyTorch implementations, inspect the exact source lines behind each finding, and test proposed fixes with small numerical examples.

[Run locally](#quick-start) · [Savant results](eval/RESULTS.md) · [14 run records](eval/results.csv) · [Scoring guide](eval/README.md) · [Source versions](corpus/manifest.json)

## Which configuration actually applies?

A sensor reports residuals in units of 2 mm. The tolerance is 4 mm. Does every channel use a threshold of 2? In **M11**, the answer depends on a build manifest, an inherited profile, a patch and a runtime exception. Slot 0 keeps a threshold and gain of 1.

In one paired test, **SubQ Savant 1.4 read 594 passages in one request** and confirmed both changes for regular slots. With iterative retrieval, the same model saw 15 passages at final review. It proposed the right conditional fix but could not confirm which profile applied. The full-context repair that preserved the exception passed all six checks.

| M11 | Full context | Iterative retrieval |
|---|---:|---:|
| Changes confirmed | 2 of 2 | 0 of 2 |
| Tokens excluding reasoning | 132,786 | 5,950 |
| Time | 174.45 s | 206.86 s |

Across M05–M11 the totals were 14/15 and 12/15. M11 accounts for the entire difference. Retrieval used fewer input tokens in every pair. These are development examples with retries and published answers. They do not establish a general advantage.

## Try a repair without an API key

Choose **M07 → Sample → Run checks**. The port runs because the class and time dimensions have the same size. The wrong axis silently changes the loss, and the reduction uses the wrong divisor.

| Selected steps | Total loss |
|---|---:|
| Original port | 2.6265 |
| Class axis only | 4.7295 |
| Divisor only | 1.3133 |
| Both fixes | **2.3648** |
| Reference | **2.3648** |

Try both checkboxes. The complete fix matches the reference on all three examples. Checks use deterministic Python math. They never execute generated code or invoke PyTorch.

## Quick start

Run locally with Python 3.12 and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/Jelee0145/formula-port-audit.git
cd formula-port-audit
uv venv --python 3.12
uv pip install -r requirements.txt
uv run --no-sync python -m uvicorn app.main:app --host 127.0.0.1 --port 8574
```

Open [localhost](http://127.0.0.1:8574/). English is the default. Select **中文** in the header for Simplified Chinese. The switch keeps the current case and mode. Live reports stay in their requested language. Switching languages never starts a paid request.

To create a standalone replay, run `uv run --no-sync python -m app.export demo.html` in compact mode. Open the file locally. It includes all 11 hand-labeled samples, citations and precomputed checks. External source links need internet access.

## Follow the evidence

- **M01–M06** cover masking, normalization, padding, equivalent scaling, a training pipeline and relative position bias.
- **M07–M09** offer four repair combinations each. M08 and M09 add 12 fictional release, layout and operator rules to the base pack (34 compact or 589 expanded passages).
- **M10–M11** offer eight combinations each. Follow 17 additional passages through the [build](corpus/contracts/build.md), [profile](corpus/contracts/profiles.md), [patch](corpus/contracts/patches.md) and [device](corpus/contracts/units.md) rules (39 compact or 594 expanded passages).

[Read the specifications in Chinese](docs/CONTRACTS.zh-CN.md). Click a citation to inspect its lines. A unique quote found elsewhere is marked for review and excluded from strict scoring. A matching quote alone cannot prove the interpretation. Map the recommendation to the available checkboxes manually. Leave unsupported proposals unverified.

## Run Savant locally

1. For expanded mode, run `uv run --no-sync python -m app.corpus` with curl installed. The downloader checks hashes and excerpts for three textbook chapters and three implementation files. The 577 base passages stay in the ignored `.corpus/` directory. Compact mode uses 22 excerpts.
2. Set `FPA_CORPUS=expanded` and provide `SUBQ_API_KEY` securely in the server environment before starting the service. No automatic .env loading. Keep credentials out of the browser, shell history, repository and screenshots. Bind only to loopback and run one instance.
3. Choose **Full context** or **Retrieval** and select **Run audit**. This sends a fixed case, reference material and any applicable project specifications to the [SubQ Responses API](https://docs.subq.ai/endpoints/responses-api/). Usage charges and provider retention policies may apply. Failures never silently fall back to samples.
4. Run both modes on the same case and language to compare citations, findings, time and tokens. Full context uses one request. Retrieval uses BM25, two model searches and a final audit with the same model and output constraints. Download JSON before refreshing. The latest manual selections appear under `manual_check`.

## Checks and attribution

```sh
uv run --no-sync python -m unittest discover -s tests -v
uv pip install playwright
uv run --no-sync python -m playwright install chromium
uv run --no-sync python tests/browser_smoke.py
```

Run browser checks against a local server without a key. Set `FPA_CHROMIUM` to use an installed Chromium executable. Expanded tests skip when the full corpus is absent. See the [original project plan](docs/PROJECT_PLAN.md).

Original code, cases and documentation use the [MIT license](LICENSE). Third-party excerpts retain their terms. Whitespace is normalized for display.

- [Dive into Deep Learning](https://d2l.ai/), Zhang, Lipton, Li and Smola, v1.0.3. [CC BY-SA 4.0 text](docs/LICENSE-D2L-TEXT) and [sample code terms](docs/LICENSE-D2L-CODE).
- PyTorch v2.5.1, copyright its contributors. [License and notices](docs/LICENSE-PYTORCH).
