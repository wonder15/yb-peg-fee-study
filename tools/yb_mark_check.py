"""Does the YB APY metric reward a stuck pool? Compare the two YB valuations the harness has, on full traces.

yb_apy (Yb2LApyTracker, the headline metric) marks the YB position with the pool's own oracle
(CryptopoolLPOracle: 2 x virtual_price x sqrt(price_scale) x aggregator) and divides by
(price_scale / initial price_scale)^(leverage/2). Every price in it is the pool's internal price_scale, not the market.
yb_external_growth_eth (YbExternalEquity) marks the LP at the market (balance0 + ETH price x balance1), subtracts the
debt and converts to ETH at the market price: what a holder could actually realise.

From the trace: external equity = (collateral x (token0 + p_cex x token1) / supply - debt + LT cash) / p_cex.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/yb_mark_check.py LABEL=TRACE_DIR [...]
"""
import json
import sys
from pathlib import Path

import numpy as np

KEYS = ("t", "token0", "token1", "total_supply", "p_cex", "price_scale", "yb_collateral_lp", "yb_debt",
        "yb_lt_stable_balance", "yb_growth")
YEAR = 365 * 86400


def load(d: Path) -> dict[str, np.ndarray]:
    cache = d / "mark_keys.npz"
    if cache.exists():
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    s = {k: np.array([float(r[k]) if r.get(k) is not None else np.nan for r in rows]) for k in KEYS}
    np.savez(cache, **s)
    return s


def main(specs: list[str]) -> None:
    print(f"{'run':34s} {'yb_apy (pool mark)':>18s} {'external (market mark)':>22s} {'gap':>7s} "
          f"{'final ps/market':>15s} {'max |ps/mkt-1|':>14s}")
    for spec in specs:
        label, path = spec.split("=", 1)
        s = load(Path(path))
        eq = (s["yb_collateral_lp"] * (s["token0"] + s["p_cex"] * s["token1"]) / s["total_supply"]
              - s["yb_debt"] + s["yb_lt_stable_balance"]) / s["p_cex"]
        yrs = (s["t"][-1] - s["t"][0]) / YEAR
        ext = 100 * ((eq[-1] / eq[0]) ** (1 / yrs) - 1)
        yb = 100 * (s["yb_growth"][-1] ** (1 / yrs) - 1)
        gap = s["price_scale"] / s["p_cex"] - 1
        print(f"{label:34s} {yb:17.2f}% {ext:21.2f}% {yb - ext:+6.2f} {100 * gap[-1]:+14.1f}% "
              f"{100 * np.abs(gap).max():13.1f}%")


if __name__ == "__main__":
    main(sys.argv[1:])
