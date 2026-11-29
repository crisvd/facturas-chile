"""Data model shared by extractors, validators and the store."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields

# SII document type codes handled by this prototype.
TIPO_FACTURA_AFECTA = 33
TIPO_FACTURA_EXENTA = 34
SUPPORTED_TIPOS = {TIPO_FACTURA_AFECTA, TIPO_FACTURA_EXENTA}
IVA_RATE_PERCENT = 19


@dataclass
class Invoice:
    tipo_dte: int | None = None
    folio: int | None = None
    fecha_emision: str | None = None  # ISO yyyy-mm-dd
    rut_emisor: str | None = None
    razon_social_emisor: str | None = None
    rut_receptor: str | None = None
    monto_neto: int | None = None
    monto_exento: int | None = None
    iva: int | None = None
    monto_total: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


FIELD_NAMES = [f.name for f in fields(Invoice)]
INT_FIELDS = {"tipo_dte", "folio", "monto_neto", "monto_exento", "iva", "monto_total"}
STR_FIELDS = set(FIELD_NAMES) - INT_FIELDS


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str  # "error" | "warning"
    message: str

    def to_dict(self) -> dict:
        return asdict(self)
