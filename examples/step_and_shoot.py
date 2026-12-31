#!/usr/bin/env python3
"""Turn the table in equal steps, pausing at each one: photogrammetry, product photos, scans.

    python examples/step_and_shoot.py COM7 --steps 36 --pause 2

Replace take_photo() with whatever triggers your camera or scanner.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import turntable_rs485 as tt


def take_photo(n, total):
    print(f"position {n} of {total}")


ap = argparse.ArgumentParser(description=__doc__,
                             formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("port")
ap.add_argument("--steps", type=int, default=36, help="stops per turn")
ap.add_argument("--pause", type=float, default=2, help="seconds to settle before each photo")
ap.add_argument("--turn", type=float, default=360, help="total degrees")
a = ap.parse_args()
if a.steps < 1:
    ap.error("--steps must be at least 1")

with tt.open_port(a.port) as port:
    for n in range(a.steps):
        time.sleep(a.pause)
        take_photo(n + 1, a.steps)
        tt.move(port, a.turn / a.steps)
