"""Where do two near-identical runs fork? Compares two full traces (same timeline) and reports the first time their
YB growth differs by more than 0.5%, the largest gap, and the market around it.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/fork_point.py TRACE_DIR_A TRACE_DIR_B
"""
import json
import sys
from pathlib import Path

import numpy as np

KEYS = ("t", "yb_growth", "price_scale", "p_cex", "n_trades")


def load(d: Path) -> dict[str, np.ndarray]:
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    return {k: np.array([float(r[k]) for r in rows]) for k in KEYS}


def utc(t: float) -> str:
    return str(np.datetime64(int(t), "s"))


def main(a_dir: str, b_dir: str) -> None:
    a, b = load(Path(a_dir)), load(Path(b_dir))
    n = min(len(a["t"]), len(b["t"]))
    if not np.array_equal(a["t"][:n], b["t"][:n]):
        raise SystemExit("timelines differ")
    t = a["t"][:n]
    rel = a["yb_growth"][:n] / b["yb_growth"][:n] - 1
    first = int(np.argmax(np.abs(rel) > 0.005)) if (np.abs(rel) > 0.005).any() else None
    worst = int(np.argmax(np.abs(rel)))
    print(f"final YB growth: A {a['yb_growth'][n - 1]:.5f}  B {b['yb_growth'][n - 1]:.5f}  (A/B - 1 = {100 * rel[-1]:+.2f}%)")
    if first is not None:
        print(f"first |A/B - 1| > 0.5%: {utc(t[first])}")
    print(f"largest gap {100 * rel[worst]:+.2f}% at {utc(t[worst])}")
    # gap by month, to show where it opens
    months = t.astype("datetime64[s]").astype("datetime64[M]")
    prev = 0.0
    for m in np.unique(months):
        k = np.flatnonzero(months == m)[-1]
        g = 100 * rel[k]
        flag = "  <== opens" if abs(g - prev) > 1.0 else ""
        print(f"  {m}  gap {g:+6.2f}%  ETH {a['p_cex'][k]:8.1f}  price_scale A {a['price_scale'][k]:8.1f} "
              f"B {b['price_scale'][k]:8.1f}{flag}")
        prev = g


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
