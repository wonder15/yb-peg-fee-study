"""Test the crux of the thesis: does volume (and rebalancing) fall as a function of downside depeg, and what does that
do to YB growth? Compares each policy's real-data replay with its own counterfactual replay (crvUSD held at $1,
tools/make_nodepeg_tapes.py), hour by hour, bucketed by the real crvUSD depeg of that hour.

For every pair (real, no-depeg) of shiftclick traces (same policy, same ETH path, same reports):
  per hour: arbitrage trades, price_scale moves (n_rebalances), YB log-growth, |price_scale/CEX - 1|
  bucket hours by the real tape's mean crvUSD depeg (q - 1, bp) in that hour
  report per bucket: hours, trades/h real vs no-depeg, rebalances/h, mean tracking gap, annualised YB growth

usage (from curve-fx-optimization):
  uv run --no-sync python ../../tools/depeg_buckets.py OUT.txt LABEL=REAL_RUN,NODEPEG_RUN [...]
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CRVUSD = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/primitives-d25-20250324-20261109/crvusd.npz"
EDGES = [-1e9, -50, -25, -10, -5, 5, 1e9]
NAMES = ["< -50 bp", "-50..-25", "-25..-10", "-10..-5", "-5..+5", "> +5 bp"]
FIELDS = ("t", "n_trades", "n_rebalances", "yb_growth", "yb_growth_par", "price_scale", "p_cex")
HOUR = 3600


def load(run: Path) -> dict[str, np.ndarray]:
    cache = run / "trace" / "buckets.npz"
    trace = sorted((run / "trace").glob("*.trace.json"))[0]
    if cache.exists() and cache.stat().st_mtime > trace.stat().st_mtime:
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    rows = json.loads(trace.read_text())
    s = {k: np.array([float(r[k]) for r in rows]) for k in FIELDS}
    np.savez(cache, **s)
    return s


def hourly(s: dict[str, np.ndarray], hours: np.ndarray) -> dict[str, np.ndarray]:
    """Sample cumulative counters and growth at each hour boundary (last trace row at or before it)."""
    i = np.searchsorted(s["t"], hours, side="right") - 1
    i = np.clip(i, 0, len(s["t"]) - 1)
    gap = np.abs(s["price_scale"] / s["p_cex"] - 1)
    cg = np.concatenate([[0.0], np.cumsum(gap)])
    j = np.searchsorted(s["t"], hours, side="right")
    gap_h = (cg[j[1:]] - cg[j[:-1]]) / np.maximum(j[1:] - j[:-1], 1)
    return {"trades": np.diff(s["n_trades"][i]), "rebal": np.diff(s["n_rebalances"][i]),
            "lg": np.diff(np.log(s["yb_growth"][i])), "lgp": np.diff(np.log(s["yb_growth_par"][i])), "gap": gap_h}


def depeg_by_hour(hours: np.ndarray) -> np.ndarray:
    with np.load(CRVUSD) as z:
        q, t0 = z["q"].astype(float), float(z["t0"])
    t = t0 + 12.0 * np.arange(len(q))
    k = np.searchsorted(hours, t, side="right") - 1
    ok = (k >= 0) & (k < len(hours) - 1)
    s = np.bincount(k[ok], weights=(q[ok] - 1) * 1e4, minlength=len(hours) - 1)
    n = np.bincount(k[ok], minlength=len(hours) - 1)
    return s / np.maximum(n, 1)


def main(out: str, specs: list[str]) -> None:
    lines = []
    p = lambda x="": lines.append(x)  # noqa: E731
    for spec in specs:
        label, pair = spec.split("=", 1)
        real_dir, cf_dir = pair.split(",")
        real, cf = load(Path(real_dir)), load(Path(cf_dir))
        t0 = max(real["t"][0], cf["t"][0])
        t1 = min(real["t"][-1], cf["t"][-1])
        hours = np.arange(np.ceil(t0 / HOUR) * HOUR, np.floor(t1 / HOUR) * HOUR + 1, HOUR)
        R, C, d = hourly(real, hours), hourly(cf, hours), depeg_by_hour(hours)
        b = np.digitize(d, EDGES[1:-1])
        p(f"== {label}: real vs crvUSD-at-$1 counterfactual, {len(hours) - 1} hours")
        p(f"{'bucket':10s} {'hours':>6s} {'share':>6s} | {'trades/h real':>13s} {'no-depeg':>9s} {'ratio':>6s} | "
          f"{'rebal/h real':>12s} {'no-depeg':>9s} | {'gap% real':>9s} {'no-depeg':>9s} | "
          f"{'YB %/yr real':>12s} {'no-depeg':>9s} {'diff':>7s} | {'YB par real':>11s} {'diff':>7s}")
        for k, name in enumerate(NAMES):
            m = b == k
            n = int(m.sum())
            if n == 0:
                continue
            yr = 365 * 24 / n
            tr, tc = R["trades"][m].mean(), C["trades"][m].mean()
            yb_r, yb_c = 100 * R["lg"][m].sum() * yr, 100 * C["lg"][m].sum() * yr
            ybp_r, ybp_c = 100 * R["lgp"][m].sum() * yr, 100 * C["lgp"][m].sum() * yr
            p(f"{name:10s} {n:6d} {n / len(d):6.1%} | {tr:13.3f} {tc:9.3f} {tr / tc if tc else float('nan'):6.2f} | "
              f"{R['rebal'][m].mean():12.3f} {C['rebal'][m].mean():9.3f} | "
              f"{100 * R['gap'][m].mean():9.3f} {100 * C['gap'][m].mean():9.3f} | "
              f"{yb_r:12.2f} {yb_c:9.2f} {yb_r - yb_c:+7.2f} | {ybp_r:11.2f} {ybp_r - ybp_c:+7.2f}")
        p("   (YB %/yr = log growth accumulated in the bucket's hours, annualised by the bucket's own length; it is the")
        p("    bucket's contribution rate, sensitive to the ETH moves that happen to fall in it)")
        p()
    Path(out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
