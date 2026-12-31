"""Deterministic validation rules. No AI is involved here, by design.

Every rule returns Issues with a stable code, so evals, dashboards and reviewers can rely on them.
Policy: ANY issue (error or warning) routes the invoice to a human. We never auto-approve on doubt.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Callable

from .models import IVA_RATE_PERCENT, SUPPORTED_TIPOS, TIPO_FACTURA_AFECTA, TIPO_FACTURA_EXENTA, Invoice, Issue
from .rut import is_valid_rut, normalize_rut

IVA_TOLERANCE_CLP = 1  # rounding differences of one peso are legitimate
MAX_AGE_DAYS = 365


def expected_iva(neto: int) -> int:
    """IVA = 19% of net, rounded half up to whole pesos (integer arithmetic: no float drift)."""
    return (neto * IVA_RATE_PERCENT * 2 + 100) // 200


def validate(
    inv: Invoice,
    *,
    company_rut: str,
    today: date,
    is_duplicate: Callable[[Invoice], bool],
    high_value_clp: int = 5_000_000,
) -> list[Issue]:
    issues: list[Issue] = []
    add = lambda code, sev, msg: issues.append(Issue(code, sev, msg))  # noqa: E731

    required = ["tipo_dte", "folio", "fecha_emision", "rut_emisor", "rut_receptor", "monto_total"]
    if inv.tipo_dte == TIPO_FACTURA_AFECTA:
        required += ["monto_neto", "iva"]
    if inv.tipo_dte == TIPO_FACTURA_EXENTA and inv.monto_neto is None:
        required.append("monto_exento")  # otherwise nothing in the document confirms the total
    for name in required:
        if getattr(inv, name) is None:
            add("MISSING_FIELD", "error", f"required field '{name}' was not extracted")

    if inv.tipo_dte is not None and inv.tipo_dte not in SUPPORTED_TIPOS:
        add("UNSUPPORTED_DOC_TYPE", "warning", f"document type {inv.tipo_dte} is not handled automatically")

    if inv.rut_emisor is not None and not is_valid_rut(inv.rut_emisor):
        add("RUT_EMISOR_INVALID", "error", f"issuer RUT {inv.rut_emisor} fails the check-digit test")
    if inv.rut_receptor is not None:
        if not is_valid_rut(inv.rut_receptor):
            add("RUT_RECEPTOR_INVALID", "error", f"receiver RUT {inv.rut_receptor} fails the check-digit test")
        elif normalize_rut(inv.rut_receptor) != normalize_rut(company_rut):
            add("RECEPTOR_MISMATCH", "error", "invoice is not addressed to our company")

    _check_amounts(inv, add)
    _check_date(inv, today, add)

    if inv.monto_total is not None and inv.monto_total >= high_value_clp:
        add("HIGH_VALUE", "warning", f"total {inv.monto_total:,} CLP requires human approval".replace(",", "."))

    if (inv.rut_emisor and inv.folio is not None and inv.tipo_dte is not None) and is_duplicate(inv):
        add("DUPLICATE", "error", "an invoice with the same issuer, type and folio was already processed")
    return issues


def _check_amounts(inv: Invoice, add) -> None:
    neto, exento, iva, total = inv.monto_neto, inv.monto_exento or 0, inv.iva, inv.monto_total
    for name, v in (("monto_neto", neto), ("monto_exento", inv.monto_exento), ("iva", iva), ("monto_total", total)):
        if v is not None and v < 0:
            add("NEGATIVE_AMOUNT", "error", f"{name} is negative")
    if total is None:
        return
    if inv.tipo_dte == TIPO_FACTURA_EXENTA:
        if iva not in (None, 0):
            add("IVA_ON_EXEMPT", "error", "an exempt invoice must not charge IVA")
        if neto is not None and neto + exento != total:
            add("TOTAL_MISMATCH", "error", "exempt + net does not equal the total")
        if neto is None and inv.monto_exento is not None and inv.monto_exento != total:
            add("TOTAL_MISMATCH", "error", "exempt amount does not equal the total")
        return
    if neto is None or iva is None:
        return  # already reported as MISSING_FIELD
    if abs(iva - expected_iva(neto)) > IVA_TOLERANCE_CLP:
        add("IVA_MISMATCH", "error", f"IVA {iva} is not {IVA_RATE_PERCENT}% of net {neto} (expected {expected_iva(neto)})")
    if neto + exento + iva != total:
        add("TOTAL_MISMATCH", "error", f"net + exempt + IVA = {neto + exento + iva}, but total says {total}")


def _check_date(inv: Invoice, today: date, add) -> None:
    if inv.fecha_emision is None:
        return
    try:
        d = date.fromisoformat(inv.fecha_emision)
    except ValueError:
        add("DATE_INVALID", "error", f"'{inv.fecha_emision}' is not a valid date")
        return
    if d > today:
        add("DATE_FUTURE", "error", "issue date is in the future")
    elif d < today - timedelta(days=MAX_AGE_DAYS):
        add("DATE_TOO_OLD", "warning", f"issue date is more than {MAX_AGE_DAYS} days old")
