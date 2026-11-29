"""CLI: python -m facturas process <file-or-dir> [--db path] [--extractor regex|ollama|gemini]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .extractors import make_extractor
from .pipeline import Processor
from .store import Store


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="facturas")
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("process", help="process one invoice text file or a folder of them")
    pr.add_argument("path", type=Path)
    pr.add_argument("--db", default=":memory:")
    pr.add_argument("--extractor", default=None)
    pr.add_argument("--today", default=None, help="override today's date (yyyy-mm-dd), useful for demos")
    args = p.parse_args(argv)

    from datetime import date
    files = sorted(args.path.glob("*.txt")) if args.path.is_dir() else [args.path]
    if not files:
        print("no .txt files found", file=sys.stderr)
        return 2
    proc = Processor(make_extractor(args.extractor), Store(args.db),
                     today=date.fromisoformat(args.today) if args.today else None)
    for f in files:
        r = proc.process(f.read_text(encoding="utf-8"), source=f.name)
        tag = "OK     " if r.decision == "auto_approved" else "REVIEW "
        print(f"{tag} {f.name:<34} {', '.join(r.codes) or '-'}")
    print("\nsummary:", proc.store.counts())
    return 0
