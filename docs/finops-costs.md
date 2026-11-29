# FinOps — Cost of processing 1,000 invoices

## Today: $0
Default extractor is regex + SQLite. Ollama is also $0 marginal (your hardware). Gemini free tier is $0 but only for test data.

## Manual baseline
```text
manual cost = invoices × minutes_per_invoice / 60 × loaded_hourly_cost
            = 1,000 × 3 / 60 × $12 = $600 per 1,000 invoices (50 hours)
```
*Assumptions: 3 min/invoice and $12/h loaded cost: replace with your own measurements.*

## With an LLM extractor (illustrative)

Tokens per invoice (text of one invoice + instruction + JSON out): ~700 input, ~120 output.
For 1,000 invoices: 0.70 M input tokens + 0.12 M output tokens.

| Option | Price assumption *(placeholders: check current prices)* | Cost / 1,000 invoices |
|--------|----------------------------------------------------------|----------------------:|
| Regex / Ollama | none | **$0** |
| Small model | $0.10 / 1M in, $0.40 / 1M out | 0.70×0.10 + 0.12×0.40 = **≈ $0.12** |
| Mid-size model | $3 / 1M in, $15 / 1M out | 0.70×3 + 0.12×15 = **≈ $3.90** |
| Vision model on scanned images | several times more input tokens per page | measure on your documents |

## Net value
```text
exception rate = 25% of invoices need a human (this eval set: 25 of 45 by design; real rates are lower)
human time     = 1,000 × 25% × 3 min = 12.5 h  → $150
saved          = $600 − $150 − model cost (≈ $0.12…$3.90) ≈ $446…$450 per 1,000 invoices
```
Even at a 25% exception rate the saving is dominated by human time; model cost is negligible. The real economics are **error avoidance** (duplicate payments, invalid tax credits) and **speed**, which is why the project optimises for *zero false approvals* instead of squeezing tokens.

## Levers
1. Use the SII XML where available (no model needed at all).
2. Regex/template first, LLM only for layouts that fail (cascade).
3. Smallest model that keeps field accuracy on your own eval set.
4. Cache by document hash (resubmissions are common).
5. Never pay a vision model for pages that already have a text layer.
