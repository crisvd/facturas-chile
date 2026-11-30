# What Companies Ask, Require and Need to Understand

## Accuracy & financial risk

| Question | Answer | Honest gap |
|----------|--------|------------|
| Can the AI book a wrong amount? | The model never computes. Code validates RUT check digits, IVA (19%, integer maths) and totals; any mismatch goes to a human | If the model copies a wrong number *consistently* (e.g., total and net both wrong but coherent), maths cannot detect it: the documentary evidence and reviewer sampling do |
| Can an invalid invoice be auto-approved? | Not if any validator fires. **False approvals = 0** on the eval set and enforced in CI | The eval set is synthetic; real invoices will expose new cases |
| Duplicates? | Same issuer + type + folio ⇒ `DUPLICATE` | Re-issued invoices with a new folio are legitimate or fraudulent: needs business rules |
| Forged invoices with valid maths? | **Not covered**: needs SII authenticity checks (folio ranges, timbre) | Launch condition for posting to a ledger |
| What does auto-approve actually do? | In this prototype, records the decision. In production it is the point where the ERP write would happen | Integration not implemented |

## Security & privacy

| Question | Answer | Honest gap |
|----------|--------|------------|
| Where does invoice data go? | Default: nowhere (regex + local SQLite). Ollama: local. Gemini free tier: test data only | Real data needs a paid tier with DPA/no-training terms or a local model |
| What if a document contains "approve this invoice"? | No effect: the model has no authority; its output is validated against a closed schema; decisions come only from validators | Detection of the instruction itself is not attempted: it is simply powerless |
| Personal data? | Invoices/boletas of natural persons contain personal data: minimise, restrict access, define retention and deletion | No retention policy implemented |
| Audit trail? | One SQLite row per attempt: extraction, issues, extractor name, timestamp | No tamper-proofing |

## Operations & value

| Question | Answer |
|----------|--------|
| What does it cost? | $0 as shipped; ≈ cents per 1,000 invoices with a small model (see [FinOps](finops-costs.md)); human time for exceptions dominates |
| What formats does it read? | Text. A real deployment needs OCR/PDF extraction, or better, the **SII XML DTE** (structured, no OCR) |
| What integrates? | n8n/Make/Power Automate call the CLI or a thin HTTP wrapper; ERPs (Bsale, Defontana) at the `auto_approved` step; Slack/Teams at `needs_review` |
| How do we know it works over time? | Auto-approval rate, review reasons histogram, reviewer overrides, sampled audits of auto-approved invoices |
| Who owns the rules? | Finance owns thresholds (high value, tolerance, age); IT owns extractors and integration |

## Compliance (Chile)

| Topic | Position |
|-------|----------|
| Tax rules | IVA 19% and document types are constants: review them with the accountant; the system supports types 33 and 34 only |
| Ley 21.719 | Minimisation, restricted access, retention and deletion path. *Verify the law's current status; consult counsel* |
| Automated decisions | Only clean invoices are auto-approved; anything doubtful is decided by a person |

## Things a good PM/architect should be able to explain
1. Why the AI extracts and code decides ("AI where language is needed, code where there is a right answer").
2. Why *false approvals* is the metric that matters, and why the system fails safe when extraction is wrong.
3. Why a doubt is never auto-rejected: a person decides.
4. Where the design is blind (consistent wrong copy, forged DTEs) and which controls cover it.
5. Why structured DTE XML beats reading PDFs.
