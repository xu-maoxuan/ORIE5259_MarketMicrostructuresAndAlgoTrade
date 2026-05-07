"""Run all standardized single-factor experiments."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = [
    ROOT / "final" / "single_factor" / "spread_compression" / "run_spread_compression.py",
    ROOT / "final" / "single_factor" / "mpq" / "run_mpq.py",
    ROOT / "final" / "single_factor" / "queue_pressure" / "run_queue_pressure.py",
    ROOT / "final" / "single_factor" / "book_slope" / "run_book_slope.py",
    ROOT / "final" / "single_factor" / "best_so_far" / "run_best_so_far.py",
    ROOT / "final" / "single_factor" / "cancel_depletion" / "run_cancel_depletion.py",
    ROOT / "final" / "single_factor" / "event_calm" / "run_event_calm.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"Running {script.relative_to(ROOT)}")
        subprocess.run([sys.executable, str(script)], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()

