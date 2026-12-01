"""Where in time does run A beat run B? Month-by-month YB growth (ETH terms) of two full traces on one timeline, with
the pool's ETH share and price_scale gap. A 'stuck' pool holds less (or more) ETH than a tracking pool, so in a
falling (rising) ETH market it gains (loses) in ETH terms: that is directional exposure, not fee income.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/monthly_gain.py TRACE_A TRACE_B [LABEL_A LABEL_B]
"""
import json
import sys
from pathlib import Path

import numpy as np

KEYS = ("t", "yb_growth", "price_scale", "p_cex", "xp_0", "xp_1", "n_trades")


def load(d: Path) -> dict[str, np.ndarray]:
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    return {k: np.array([float(r[k]) for r in rows]) for k in KEYS}


def main(a_dir: str, b_dir: str, la: str = "A", lb: str = "B") -> None:
    a, b = load(Path(a_dir)), load(Path(b_dir))
    n = min(len(a["t"]), len(b["t"]))
    t = a["t"][:n]
    months = t.astype("datetime64[s]").astype("datetime64[M]")
    print(f"{'month':8s} {'ETH':>6s} {'ETH chg':>8s} | {la + ' YB':>9s} {lb + ' YB':>9s} {'diff':>7s} | "
          f"{la + ' ETH%':>8s} {lb + ' ETH%':>8s} | {la + ' gap':>8s} {lb + ' gap':>8s}")
    cum = 0.0
    tot = {"up": 0.0, "down": 0.0}
    prev = 0
    for m in np.unique(months):
        k = np.flatnonzero(months == m)
        i1 = k[-1]
        i0 = prev
        ga = 100 * (a["yb_growth"][i1] / a["yb_growth"][i0] - 1)
        gb = 100 * (b["yb_growth"][i1] / b["yb_growth"][i0] - 1)
        eth = 100 * (a["p_cex"][i1] / a["p_cex"][i0] - 1)
        sa = 100 * np.median(a["xp_1"][k] / (a["xp_0"][k] + a["xp_1"][k]))
        sb = 100 * np.median(b["xp_1"][k] / (b["xp_0"][k] + b["xp_1"][k]))
        gpa = 100 * (a["price_scale"][i1] / a["p_cex"][i1] - 1)
        gpb = 100 * (b["price_scale"][i1] / b["p_cex"][i1] - 1)
        cum += ga - gb
        tot["up" if eth >= 0 else "down"] += ga - gb
        print(f"{str(m):8s} {a['p_cex'][i1]:6.0f} {eth:+7.1f}% | {ga:+8.2f}% {gb:+8.2f}% {ga - gb:+6.2f} | "
              f"{sa:7.1f}% {sb:7.1f}% | {gpa:+7.1f}% {gpb:+7.1f}%")
        prev = i1
    print(f"\nsum of monthly differences {cum:+.2f} pt (whole window); in months ETH rose {tot['up']:+.2f}, "
          f"in months ETH fell {tot['down']:+.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:])
