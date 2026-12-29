#!/usr/bin/env python3
"""Root wrapper to seed curated DubLoop demo data into the configured database."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.scripts.seed_on_boot import seed_all  # noqa: E402

if __name__ == "__main__":
    seed_all()
