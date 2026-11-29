"""SQLite persistence (stdlib). Keeps every decision for audit and powers duplicate detection."""
from __future__ import annotations

import json
import sqlite3
import time

from .models import Invoice, Issue

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    rut_emisor TEXT, tipo_dte INTEGER, folio INTEGER,
    decision TEXT NOT NULL,
    extractor TEXT NOT NULL,
    invoice_json TEXT NOT NULL,
    issues_json TEXT NOT NULL,
    processed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_invoice_key ON invoices (rut_emisor, tipo_dte, folio);
"""


class Store:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def is_duplicate(self, inv: Invoice) -> bool:
        row = self.db.execute(
            "SELECT 1 FROM invoices WHERE rut_emisor=? AND tipo_dte=? AND folio=? LIMIT 1",
            (inv.rut_emisor, inv.tipo_dte, inv.folio),
        ).fetchone()
        return row is not None

    def record(self, source: str, inv: Invoice, decision: str, issues: list[Issue], extractor: str) -> int:
        cur = self.db.execute(
            "INSERT INTO invoices (source, rut_emisor, tipo_dte, folio, decision, extractor, invoice_json,"
            " issues_json, processed_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (source, inv.rut_emisor, inv.tipo_dte, inv.folio, decision, extractor,
             json.dumps(inv.to_dict(), ensure_ascii=False),
             json.dumps([i.to_dict() for i in issues], ensure_ascii=False),
             time.strftime("%Y-%m-%dT%H:%M:%S")),
        )
        self.db.commit()
        return cur.lastrowid

    def counts(self) -> dict[str, int]:
        return dict(self.db.execute("SELECT decision, COUNT(*) FROM invoices GROUP BY decision").fetchall())

    def review_queue(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT id, source, issues_json FROM invoices WHERE decision='needs_review' ORDER BY id"
        ).fetchall()
        return [{"id": r[0], "source": r[1], "issues": json.loads(r[2])} for r in rows]
