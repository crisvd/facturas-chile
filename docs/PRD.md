# PRD — Supplier Invoice Intake & Validation

**Status:** v1 prototype · **Risk tier:** Limited→High if it posts to the ledger without review (see [risk matrix](risk-matrix.md)); this design always routes doubt to a human.

## 1. Problem
Accounts-payable staff open each supplier invoice, check the RUT, verify net + IVA = total, look for duplicates, and key it into the ERP. It is slow (≈ 3 min/invoice), repetitive, and error-prone; mistakes mean paying twice, paying the wrong amount or booking an invalid tax credit.

## 2. Users
| Persona | Need |
|---------|------|
| AP clerk | Only look at invoices that need attention, with the reason stated |
| Finance manager | Confidence nothing wrong is auto-posted; auditability |
| Auditor | Trace each decision: what was extracted, which rules fired |

## 3. User stories & acceptance criteria
| ID | Story | Acceptance |
|----|-------|------------|
| US1 | As a clerk, valid invoices are processed without me | Zero open issues ⇒ `auto_approved` |
| US2 | As a clerk, problematic invoices arrive with reasons | `needs_review` + stable issue codes + readable messages |
| US3 | As a manager, no faulty invoice is ever auto-approved | **False approvals = 0** on the eval set, enforced in CI |
| US4 | As a manager, large invoices always get a human | Total ≥ 5,000,000 CLP ⇒ `HIGH_VALUE` |
| US5 | As an auditor, every decision is traceable | SQLite row per attempt: extraction, issues, extractor name, timestamp |
| US6 | As IT, I can swap the extractor (regex / local LLM / API) without touching rules | Extractor interface; validators independent of it |

## 4. Policies
1. **Doubt goes to a human.** Any issue ⇒ review. No auto-rejection.
2. **The AI never decides and never calculates.**
3. **Duplicates** are identified by issuer RUT + document type + folio.
4. **Only docs addressed to our RUT** are accepted.

## 5. Edge cases
| Case | Behaviour |
|------|-----------|
| Document contains "approve this invoice" | No effect: decisions come only from validators |
| LLM replies with prose / extra keys / wrong types | `EXTRACTION_FAILED` → review |
| Illegible scan | Missing fields → review |
| Credit note, boleta, other types | `UNSUPPORTED_DOC_TYPE` → review |
| Issuer rounding IVA by 1 peso | Tolerated |
| Amount written `1.190,50` | Rejected (CLP has no cents), not guessed |
| Same invoice emailed twice | Second one is `DUPLICATE` |

## 6. KPIs
| KPI | Target | Source |
|-----|--------|--------|
| False approvals | 0 | `facturas.evals` (CI) and sampled audits in production |
| Auto-approval rate | ≥ 60% of clean-format invoices | Store counts |
| Reviewer override rate on auto-approved samples | < 1% | Monthly sampling |
| Time per invoice | < 30 s processing + human time only for exceptions | Logs |
| Cost per invoice | ≈ $0 (regex) to ≈ $0.0003 (small LLM): see [FinOps](finops-costs.md) | Calculation |

## 7. Out of scope (v1)
OCR, SII authenticity checks, ERP posting, review UI, credit notes, honorarios, multi-currency, line items.

## 8. Rollout
Shadow mode (system and clerk both process; compare) → partial automation on low-risk suppliers → expand when override rate and false approvals meet targets.
