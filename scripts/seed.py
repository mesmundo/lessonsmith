"""Seed the standards table from data/standards_seed.json.

Idempotent: existing codes are skipped, so it's safe to re-run (and safe to run
on every Render deploy). Point it at any JSON file with the same shape to import
the full national corpus later.

Usage:
    python -m scripts.seed [path/to/standards.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy import select

from app.db import SessionLocal, init_db
from app.models import Standard

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "standards_seed.json"


def seed(path: Path) -> None:
    init_db()
    records = json.loads(path.read_text())
    db = SessionLocal()
    try:
        existing = {code for (code,) in db.execute(select(Standard.code))}
        added = 0
        for rec in records:
            if rec["code"] in existing:
                continue
            db.add(
                Standard(
                    framework=rec["framework"],
                    subject=rec["subject"],
                    grade=str(rec["grade"]),
                    code=rec["code"],
                    description=rec["description"],
                )
            )
            added += 1
        db.commit()
        total = len(list(db.scalars(select(Standard.id))))
        print(f"Seeded {added} new standards ({total} total) from {path.name}")
    finally:
        db.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    seed(target)
