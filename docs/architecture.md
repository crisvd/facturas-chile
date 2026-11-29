# Architecture: Hybrid AI + Deterministic Pipeline

```mermaid
flowchart LR
    IN[Invoice text<br/>email / folder / OCR] --> EX{Extractor}
    EX -->|regex default| INV[Invoice object<br/>10 typed fields]
    EX -->|Ollama / Gemini<br/>strict JSON contract| INV
    EX -->|bad JSON / extra keys / wrong types| FAIL[EXTRACTION_FAILED]
    INV --> VAL[Validators<br/>pure code]
    VAL -->|no issues| OK[auto_approved]
    VAL -->|any issue| REV[needs_review]
    FAIL --> REV
    OK --> DB[(SQLite)]
    REV --> DB
    DB --> Q[Review queue]
    OK -.future.-> ERP[(ERP: Bsale / Defontana)]
    REV -.future.-> SL[Slack / Teams alert]
```

## Why never let the LLM do the maths or the checks

| Task | LLM | Code |
|------|-----|------|
| Read messy layouts, labels, formats | Strength | Brittle (regex) |
| RUT modulo-11 check digit | Unreliable: pattern-matches digits instead of computing | Exact |
| 19% IVA, sums, rounding | Frequent small errors | Exact (integers) |
| Duplicate detection | No memory of past invoices | One SQL query |
| Business policy (≥ 5M needs approval) | Can be talked out of it | Cannot |
| Resist hidden instructions in a document | Weak | Not applicable: code does not read prose |

So the split is: **AI where language understanding is needed, code wherever there is a right answer.** This is the pattern for most enterprise AI automation.

## Trust boundaries

1. **Document text is untrusted.** It may contain instructions. The extractor has no tools and no authority; its output is parsed against a closed schema.
2. **Extractor output is untrusted.** It is validated by rules that do not depend on the extractor.
3. **Only code approves.** `auto_approved` requires zero issues from the validators.

## Money and dates

- CLP has no decimals: amounts are integers. IVA is computed `(neto × 19 × 2 + 100) // 200` (round half up, no floats), with ±1 peso tolerance because issuers round differently.
- Chilean formats are normalised in `normalize.py` (`$ 1.190.000`, `15 de marzo de 2026`, `15-03-2026`). Ambiguous amounts such as `1.190,50` are rejected, not guessed.
- The pipeline takes an injectable `today`, so evals are deterministic.

## Persistence

SQLite table `invoices(source, rut_emisor, tipo_dte, folio, decision, extractor, invoice_json, issues_json, processed_at)`. Every attempt is stored, including duplicates, giving an audit trail. The duplicate key is `(rut_emisor, tipo_dte, folio)`, the same identity the SII uses for a DTE.

## Where this plugs into n8n / Make

The CLI reads text files and prints a result per invoice. In n8n: *Email trigger / Drive trigger → Extract text (PDF node) → Execute Command `python -m facturas process file.txt` (or an HTTP wrapper) → IF `auto_approved` → ERP node, ELSE → Slack node with the issue codes.* The orchestration is the easy part; the value is in the contract between steps (strict JSON in, issue codes out).

## Production path

- Prefer the **SII XML (DTE)** where available: structured, no OCR.
- Verify authenticity with SII services (folio range, timbre).
- Review UI with the issue codes as reasons; log reviewer decisions to measure the real false-review rate.
- Metrics: auto-approval rate, review reasons histogram, reviewer overrides, cost per invoice.
