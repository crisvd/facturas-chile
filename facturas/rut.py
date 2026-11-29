"""Chilean RUT utilities (modulo-11 check digit). Pure code: an LLM must never do this."""
from __future__ import annotations

import re

_RUT = re.compile(r"(?<![\d.])(\d{1,2}(?:\.?\d{3}){2})\s?-\s?([\dkK])(?![\w])")


def check_digit(number: int | str) -> str:
    total, mult = 0, 2
    for d in reversed(str(number)):
        total += int(d) * mult
        mult = mult + 1 if mult < 7 else 2
    r = 11 - total % 11
    return "K" if r == 10 else "0" if r == 11 else str(r)


def normalize_rut(raw: str | None) -> str | None:
    """'76.123.456-0' / '76123456-0' / '76123456 - 0' -> '76123456-0'. None if it is not RUT-shaped."""
    if not raw:
        return None
    m = _RUT.search(raw.strip())
    if not m:
        return None
    return f"{m.group(1).replace('.', '')}-{m.group(2).upper()}"


def is_valid_rut(raw: str | None) -> bool:
    n = normalize_rut(raw)
    if not n:
        return False
    body, dv = n.split("-")
    return 1_000_000 <= int(body) <= 99_999_999 and check_digit(body) == dv


def format_rut(raw: str) -> str:
    n = normalize_rut(raw)
    if not n:
        raise ValueError(f"not a RUT: {raw!r}")
    body, dv = n.split("-")
    return f"{int(body):,}".replace(",", ".") + f"-{dv}"


def find_ruts(text: str) -> list[str]:
    """All RUT-shaped tokens in order of appearance, normalised (validity NOT checked here)."""
    return [f"{m.group(1).replace('.', '')}-{m.group(2).upper()}" for m in _RUT.finditer(text)]
