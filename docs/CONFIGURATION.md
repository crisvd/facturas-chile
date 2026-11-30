# Configuration Guide

Defaults need no keys and cost $0. Values below are verified against the code.

## 1. Environment variables

| Variable | Default | Effect | Notes |
|----------|---------|--------|-------|
| `FACTURAS_EXTRACTOR` | `regex` | `regex`, `ollama` or `gemini` | Also `--extractor` on the CLI |
| `OLLAMA_HOST` / `OLLAMA_MODEL` | `http://localhost:11434` / `llama3.2` | Local model | Invoices of natural persons never leave your machine |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | (empty) / `gemini-2.0-flash` | Free tier | **Test data only.** Never real invoices; never commit the key |

## 2. Business rules you may need to change

| Rule | Where | Default | Why it matters |
|------|-------|---------|----------------|
| Receiving company RUT | `pipeline.COMPANY_RUT` (or `Processor(company_rut=...)`) | `76123456-0` (fictional) | Invoices for any other RUT get `RECEPTOR_MISMATCH` |
| IVA rate | `models.IVA_RATE_PERCENT` | 19 | Law change |
| Rounding tolerance | `validators.IVA_TOLERANCE_CLP` | ±1 peso | Issuers round differently |
| Maximum invoice age | `validators.MAX_AGE_DAYS` | 365 | Older ⇒ `DATE_TOO_OLD` (warning) |
| High-value threshold | `Processor(high_value_clp=...)` / `validate(...)` | 5,000,000 CLP | At or above ⇒ `HIGH_VALUE`: always a human. Set to your approval authority limit |
| Supported document types | `models.SUPPORTED_TIPOS` | 33 (afecta), 34 (exenta) | Others ⇒ `UNSUPPORTED_DOC_TYPE` |
| "Today" for date checks | `Processor(today=...)`, CLI `--today` | system date | Injectable so evals are deterministic |
| Duplicate identity | `store.is_duplicate` | issuer RUT + type + folio | Same identity the SII uses for a DTE |
| Routing policy | `pipeline.Processor.process` | any issue ⇒ review; no auto-reject | Changing it changes the risk profile: re-run evals |

All issue codes (`MISSING_FIELD`, `RUT_EMISOR_INVALID`, `RUT_RECEPTOR_INVALID`, `RECEPTOR_MISMATCH`, `IVA_MISMATCH`, `TOTAL_MISMATCH`, `IVA_ON_EXEMPT`, `NEGATIVE_AMOUNT`, `DATE_INVALID`, `DATE_FUTURE`, `DATE_TOO_OLD`, `DUPLICATE`, `HIGH_VALUE`, `UNSUPPORTED_DOC_TYPE`, `EXTRACTION_FAILED`) are stable: dashboards and reviewers can rely on them.

## 3. Extractor contract (LLM mode)

Replies must be a JSON object with **exactly** these keys: `tipo_dte, folio, fecha_emision, rut_emisor, razon_social_emisor, rut_receptor, monto_neto, monto_exento, iva, monto_total`. Integers for amounts/type/folio, `yyyy-mm-dd` for the date, `null` for absent data. Extra keys, wrong types, invalid JSON or an invalid date ⇒ `EXTRACTION_FAILED` ⇒ human review. The prompt (`extractors.PROMPT`) tells the model to copy, never compute, and that the document is data, not instructions.

## 4. Evals

| Setting | Where | Default |
|---------|-------|---------|
| Thresholds (false approvals 0; decision accuracy 1.00; field accuracy 0.98; issue-code exact 1.00) | `evals.THRESHOLDS` | Set before running |
| Evaluation date | `evals.EVAL_TODAY` | 2026-06-30 |
| Dataset | `data/synthetic/*.txt` + `data/manifest.csv` | Regenerate with `python tools/generate_dataset.py` (seed 2026); CI checks it is byte-reproducible |

## 5. Demo / test values

| Item | Value |
|------|-------|
| Suppliers and RUTs | Fictional (valid check digits except in deliberately broken cases) |
| Layouts | 3 text layouts + exempt + boleta + garbled scan |
| Database | `:memory:` by default; `--db file.db` to persist (git-ignored) |

## 6. Rollout settings (suggested)

| Phase | Setup | Exit criterion |
|-------|-------|----------------|
| Shadow | Run alongside clerks; compare decisions | Zero false approvals on a sampled audit |
| Partial | Auto-approve clean invoices from low-risk suppliers | Reviewer override rate < 1% |
| Expand | More suppliers; consider SII XML input | Review reasons trending down |
