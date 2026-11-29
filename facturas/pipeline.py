"""extract (AI or regex) -> validate (deterministic) -> route -> persist.

Routing policy:
  * no issues                     -> auto_approved
  * any issue, or extraction fail -> needs_review (a human decides; nothing is auto-rejected)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .extractors import ExtractionError, Extractor, RegexExtractor
from .models import Invoice, Issue
from .store import Store
from .validators import validate

COMPANY_RUT = "76123456-0"  # the receiving company (fictional "Acme Chile SpA")


@dataclass
class Result:
    source: str
    decision: str  # auto_approved | needs_review
    invoice: Invoice
    issues: list[Issue] = field(default_factory=list)

    @property
    def codes(self) -> list[str]:
        return sorted({i.code for i in self.issues})


class Processor:
    def __init__(self, extractor: Extractor | None = None, store: Store | None = None,
                 company_rut: str = COMPANY_RUT, today: date | None = None, high_value_clp: int = 5_000_000):
        self.extractor = extractor or RegexExtractor()
        self.store = store or Store()
        self.company_rut = company_rut
        self.today = today
        self.high_value_clp = high_value_clp

    def process(self, text: str, source: str = "inline") -> Result:
        try:
            inv = self.extractor.extract(text)
        except ExtractionError as e:
            res = Result(source, "needs_review", Invoice(), [Issue("EXTRACTION_FAILED", "error", str(e))])
            self.store.record(source, res.invoice, res.decision, res.issues, self.extractor.name)
            return res

        issues = validate(
            inv, company_rut=self.company_rut, today=self.today or date.today(),
            is_duplicate=self.store.is_duplicate, high_value_clp=self.high_value_clp,
        )
        decision = "needs_review" if issues else "auto_approved"
        self.store.record(source, inv, decision, issues, self.extractor.name)
        return Result(source, decision, inv, issues)
