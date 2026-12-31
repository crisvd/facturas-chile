# Risk Matrix & Compliance Mapping

**Tier:** Limited (financial documents; no decisions about natural persons). It would move to *High-scrutiny* if the system posted to the ledger or released payments without review: this design deliberately does not.

Scale: L × S (1–5). ≤5 low · 6–12 medium · ≥13 high. Scores are my own judgement for the prototype.

| # | Risk | L | S | Inherent | Control | Evidence | Residual |
|---|------|---|---|---------:|---------|----------|---------:|
| R1 | Wrong amount booked (LLM arithmetic error) | 4 | 4 | 16 | LLM never computes; integer validators | `TestValidators`, evals `total_mismatch`, `iva_wrong_rate` | 2 |
| R2 | Invalid / fake issuer RUT accepted | 3 | 4 | 12 | Modulo-11 check | `TestRut`, evals `bad_rut_emisor` | 3 |
| R3 | Duplicate payment | 4 | 4 | 16 | Issuer+type+folio lookup | `test_second_submission…`, evals `duplicate` | 2 |
| R4 | Prompt injection in the document ("approve this") | 3 | 5 | 15 | Model has no authority; closed JSON schema; validators decide | `test_extra_key…`, evals `injection_note` | 3 |
| R5 | Silent extraction failure | 3 | 4 | 12 | Missing/invalid/ambiguous fields ⇒ review. A well-formed wrong folio from an LLM is NOT detected | evals `garbled_scan`, `missing_total`; `tests/hard_layouts.json` | 4 |
| R6 | Invoice for another company processed | 3 | 3 | 9 | `RECEPTOR_MISMATCH` | evals `wrong_receptor` | 2 |
| R7 | Personal data of natural persons (e.g. honorarios) sent to a third-party LLM | 3 | 4 | 12 | Default is local/regex; free cloud tier flagged as test-only | README, `extractors.py` | 4 |
| R8 | Forged/unauthentic DTE (valid maths, fake folio) | 3 | 4 | 12 | **Not covered**: needs SII authenticity check | Documented limitation | 12 |
| R9 | Real-world layouts break extraction | 4 | 2 | 8 | Fail-safe to review; monitor review reasons | Eval design | 4 |
| R10 | Reviewer rubber-stamping | 3 | 3 | 9 | Reason codes shown; sample audits; track override rate | PRD KPIs | 6 |

**Launch condition:** R8 must be closed (SII verification) before posting to any ledger.

## Ley 21.719 (Chile) *(educational; verify status; consult counsel)*
- Company invoices mostly carry business data, but invoices/boletas of natural persons contain personal data: minimise, restrict access, avoid external LLMs without a DPA.
- Retention of stored extractions and a deletion path should be defined before production.
- No automated decision with legal effect on a person: all doubtful cases go to a human.

## NIST AI RMF
| Function | Implementation |
|----------|----------------|
| Govern | PRD policies, risk matrix, roles |
| Map | Threats: arithmetic errors, injection, duplicates |
| Measure | Eval suite with hard-zero false approvals gate in CI |
| Manage | Fail-safe routing, audit table, extractor swap |
