#!/usr/bin/env python3
"""
CLI wrapper: process a reel video into temp MD and ask the LLM.

Examples:
  python scripts/process_reel.py --video sample.mp4 --caption "Alleppey houseboat"
  python scripts/process_reel.py --video sample.mp4 --question "Can we do this from Bangalore in a weekend?"
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reel_pipeline import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
