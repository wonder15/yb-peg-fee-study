"""Why does price_scale freeze in a 'stuck' run? Test the pool's two rebalance gates on the full trace.

The pool (twocrypto.hpp tweak_price, mirroring the Vyper) moves price_scale only when
  (1) vp_boosted > lp_xcp_profit   (the pool holds profit above the LP-protected level: 'profit ready'), and
  (2) after the move, new virtual price >= lp_xcp_profit (burning unlocked donation shares to get there).
So price_scale can only follow the market while the pool has a profit buffer to pay for the rebalancing loss.

For a stuck and a normal trace this prints, by month: the share of samples where gate (1) is closed, the buffer
vp_boosted / lp_xcp_profit - 1, the unlocked donation shares, price_scale vs ETH, and n_rebalances.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/stuck_mechanics.py STUCK_TRACE_DIR NORMAL_TRACE_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np

KEYS = ("t", "vp_boosted", "lp_xcp_profit", "vp", "price_scale", "p_cex", "price_oracle", "n_rebalances", "n_trades",
        "donation_unlocked", "donation_shares", "total_supply", "yb_growth")


def load(d: Path) -> dict[str, np.ndarray]:
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    return {k: np.array([float(r[k]) if r.get(k) is not None else np.nan for r in rows]) for k in KEYS}


def report(label: str, s: dict[str, np.ndarray]) -> None:
    months = s["t"].astype("datetime64[s]").astype("datetime64[M]")
    print(f"== {label}")
    print(f"{'month':8s} {'gate1 closed':>12s} {'buffer bp':>10s} {'unlocked/supply':>16s} {'ETH':>8s} "
          f"{'price_scale':>11s} {'gap':>7s} {'rebal':>6s} {'trades':>7s}")
    for m in np.unique(months):
        k = months == m
        last = np.flatnonzero(k)[-1]
        first = np.flatnonzero(k)[0]
        closed = np.mean(s["vp_boosted"][k] <= s["lp_xcp_profit"][k])
        buf = 1e4 * np.median(s["vp_boosted"][k] / s["lp_xcp_profit"][k] - 1)
        unl = np.median(s["donation_unlocked"][k] / s["total_supply"][k])
        gap = 100 * (s["price_scale"][last] / s["p_cex"][last] - 1)
        print(f"{str(m):8s} {100 * closed:11.0f}% {buf:10.1f} {100 * unl:15.3f}% {s['p_cex'][last]:8.0f} "
              f"{s['price_scale'][last]:11.0f} {gap:+6.1f}% {s['n_rebalances'][last] - s['n_rebalances'][first]:6.0f} "
              f"{s['n_trades'][last] - s['n_trades'][first]:7.0f}")
    print()


def main(stuck: str, normal: str) -> None:
    report(f"STUCK run: {stuck}", load(Path(stuck)))
    report(f"NORMAL run: {normal}", load(Path(normal)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
