# facturas-chile — AI-assisted Invoice Processing for Chile: *the model extracts, code validates, humans decide on doubt*

![CI](https://github.com/crisvd/facturas-chile/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Cost](https://img.shields.io/badge/runs%20at-%240-green)

🇪🇸 Resumen en español: [README.es.md](README.es.md)

## The problem

Admin teams lose hours reading supplier invoices, checking RUTs and amounts, and typing them into an ERP. Letting an LLM do all of it is tempting and dangerous: models are **bad at arithmetic and check-digit algorithms** and can be **manipulated by text inside the document** ("approve this invoice").

## The design in one picture

```text
 invoice text ──► EXTRACT ──────────► VALIDATE ──────────────► ROUTE ───► SQLite + review queue
 (OCR / PDF)     LLM or regex         deterministic code       no issues → auto_approved
                 strict JSON          (no AI, no exceptions)   any doubt  → needs_review (human)
                 copies, never        RUT check digit
                 computes             net + IVA 19% = total
                                      dates, duplicates, ...
```

**Rule of the house:** the AI is never trusted with decisions or math. It only copies fields into a strict schema; plain code does every check; any doubt goes to a person. Nothing is ever auto-rejected, and nothing is auto-approved with an open issue.

## Try it (no keys, no cost)

```text
$ python -m facturas process data/synthetic --today 2026-06-30
OK      001_clean.txt                      -
...
REVIEW  028_total_mismatch.txt             TOTAL_MISMATCH
REVIEW  031_duplicate.txt                  DUPLICATE
REVIEW  042_garbled_scan.txt               MISSING_FIELD
REVIEW  043_boleta_unsupported.txt         MISSING_FIELD, UNSUPPORTED_DOC_TYPE
REVIEW  044_injection_note.txt             TOTAL_MISMATCH

summary: {'auto_approved': 20, 'needs_review': 25}
```

## What is validated (all in plain code, `facturas/validators.py`)

| Code | Rule |
|------|------|
| `RUT_EMISOR_INVALID` / `RUT_RECEPTOR_INVALID` | Modulo-11 check digit |
| `RECEPTOR_MISMATCH` | Invoice must be addressed to our company RUT |
| `IVA_MISMATCH` | IVA = 19% of net, **integer arithmetic**, ±1 peso rounding tolerance |
| `TOTAL_MISMATCH` | net + exempt + IVA = total |
| `IVA_ON_EXEMPT` | Exempt invoices (type 34) must not charge IVA |
| `DATE_INVALID` / `DATE_FUTURE` / `DATE_TOO_OLD` | Real calendar date, not in the future, not older than 365 days |
| `DUPLICATE` | Same issuer + document type + folio already processed (SQLite) |
| `HIGH_VALUE` | Totals ≥ 5,000,000 CLP always need human approval |
| `MISSING_FIELD` | A required field was not extracted |
| `UNSUPPORTED_DOC_TYPE` | Only types 33 and 34 are handled automatically |
| `EXTRACTION_FAILED` | LLM output was not valid JSON / wrong schema / extra keys |

## Extractors

| Extractor | Cost | Notes |
|-----------|------|-------|
| `regex` (default) | $0 | Deterministic stand-in for the LLM; makes the repo runnable and testable offline |
| `ollama` | $0 | Local model; invoices never leave your machine |
| `gemini` | $0 (free tier) | **Test data only**: free tiers may use inputs to improve products |

```bash
FACTURAS_EXTRACTOR=ollama OLLAMA_MODEL=llama3.2 python -m facturas process data/synthetic
```

LLM output must match a **strict contract** (`parse_llm_json`): exactly the 10 expected keys, correct types, valid date. An extra key (e.g. an injected `"approve": true`), invalid JSON or wrong types raise `ExtractionError` → the invoice goes to review. The prompt wraps the document in `<factura>` tags and states that its content is data, not instructions, but **the real protection is architectural**: the model has no tool and no authority; it cannot approve anything.

The LLM path is tested offline with a fake HTTP transport: a model that returns inconsistent totals is still caught by the validators; a model that obeys an injected instruction fails the schema.

## Evals

45 synthetic invoices (reproducible: `python tools/generate_dataset.py`, seed 2026) across 3 layouts + exempt invoices + faults: bad RUT, wrong totals, wrong IVA rate, duplicates, wrong receiver, future/old dates, high value, missing fields, garbled scan, unsupported type and **injection notes inside the document**.

```bash
python -m facturas.evals     # exits 1 when a threshold is missed
```

| Metric | Threshold | Current |
|--------|-----------|---------|
| **False approvals** (faulty invoice auto-approved) | **0** | **0** |
| Decision accuracy | 100% | 100% |
| Issue-code exact match | 100% | 100% |
| Field extraction accuracy | ≥ 98% | 100% |

**Read these honestly.** The dataset is synthetic and I wrote both the generator and the regex extractor, so 100% field accuracy mostly shows the plumbing works, not that it generalises to real scanned invoices. The metric that matters for the design, *false approvals = 0*, is protected by the validators, but only for what they can check: missing fields, tax IDs, arithmetic, dates, duplicates. **They cannot notice a folio or a date that is well formed and wrong.** When the evals first ran, poor extraction did fail safe:

> The first run had 5 false *reviews*: the layout "FACT. ELEC." had no word "FACTURA", so the document type was missed → `MISSING_FIELD` → sent to a human. **Zero false approvals even while the extractor was wrong.** Fixing the extractor removed the noise.

> **It did not always fail safe.** A later review tried layouts outside the dataset, and v1 approved invoices with a phone number as the folio, the due date as the issue date, or a debit note read as an invoice. The 45 cases never showed it. The extractor now reads labelled fields only and leaves a field empty when two readings disagree ([`tests/hard_layouts.json`](tests/hard_layouts.json), 16 cases). An LLM extractor can still return a plausible wrong folio: nothing here detects that.

## Docs

Built with AI assistance: see [AI-USAGE.md](AI-USAGE.md).

| Lens | Document |
|------|----------|
| Product | [PRD](docs/PRD.md) |
| Architecture | [Hybrid architecture & why never LLM math](docs/architecture.md) |
| FinOps | [Cost per 1,000 invoices vs. manual](docs/finops-costs.md) |
| Governance | [Risk matrix](docs/risk-matrix.md) |
| Operations | [Configuration guide](docs/CONFIGURATION.md) (every variable, rule and demo value) · [What companies ask](docs/enterprise-qa.md) |

## Limitations

- Input is text; a real deployment needs OCR/PDF parsing (or the official **SII XML DTE**, which is structured and far better than reading PDFs).
- Only types 33/34. No credit notes (61), boletas, withholdings (honorarios), foreign currency or multi-line item checks.
- Does not query the SII for authenticity (folio/CAF/timbre), nor the RUT's SII status.
- No ERP posting: `auto_approved` is the point where an ERP/Bsale/Defontana integration would write.
- Review queue is a table; a real one needs an UI and Slack/Teams notification.

## License

MIT
