"""Parsing of Chilean money and date formats into canonical values."""
from __future__ import annotations

import re
from datetime import date

MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def parse_clp(raw: str | int | None) -> int | None:
    """'$ 1.190.000' -> 1190000. CLP has no decimals; a decimal comma/point with cents is rejected (None)."""
    if raw is None:
        return None
    if isinstance(raw, int):
        return raw
    s = re.sub(r"[\s$]|CLP", "", str(raw))
    if not s or not re.fullmatch(r"\d{1,3}(?:\.\d{3})+|\d+", s):
        return None
    return int(s.replace(".", ""))


def parse_date(raw: str | None) -> str | None:
    """Accepts dd-mm-yyyy, dd/mm/yyyy, yyyy-mm-dd and '15 de marzo de 2026'. Returns ISO or None if invalid."""
    if not raw:
        return None
    s = raw.strip().lower()
    y = m = d = None
    if (mt := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)):
        y, m, d = map(int, mt.groups())
    elif (mt := re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", s)):
        d, m, y = map(int, mt.groups())
    elif (mt := re.fullmatch(r"(\d{1,2}) de ([a-zñ]+) de (\d{4})", s)):
        d, y = int(mt.group(1)), int(mt.group(3))
        m = MONTHS.get(mt.group(2))
    if not (y and m and d):
        return None
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None
