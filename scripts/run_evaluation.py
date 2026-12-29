#!/usr/bin/env python3
"""Root wrapper executing the reproducible DubLoop offline AI benchmark."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
target = ROOT / "evaluation" / "benchmarks" / "run_benchmark.py"
raise SystemExit(subprocess.call([sys.executable, str(target)]))
