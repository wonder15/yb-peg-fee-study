"""Locate input-data anomalies: Binance-derived tape prices vs Pyth Pro ETH/USD reports, and the crvUSD rate.

For each 12 s slot in [FROM, TO): tape price (ETH in USDC, Binance ETH/USDT x USDC/USDT), arb_price (in crvUSD),
the latest Pyth report at or before the slot, and q (crvUSD/USDC). Prints per-hour max |tape/pyth - 1|, the slots
where it exceeds THRESH, and the contiguous anomaly interval(s) found. Also scans the whole window for the largest
deviations, so other anomalies are not missed.

usage (from curve-fx-optimization):
  uv run --no-sync python ../../tools/anomaly_scan.py [FROM=2026-10-28] [TO=2026-11-02] [THRESH_BP=30]
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / "curve-fx-sim/curve-fx-optimization/data/market"
TAPE = MARKET / "binance/spot/blocks-20250324-d25-20261109/eth-d22-blocks-20250324-20261109.npz"
PYTH = MARKET / "pyth/ethusd-20261109/reports-20250324-20261109.npz"
CRVUSD = MARKET / "primitives-d25-20250324-20261109/crvusd.npz"


def utc(t):
    return str(np.datetime64(int(t), "s"))


def main(args: dict[str, str]) -> None:
    lo = int(np.datetime64(args.get("FROM", "2026-10-28") + "T00:00:00", "s").astype(int))
    hi = int(np.datetime64(args.get("TO", "2026-11-02") + "T00:00:00", "s").astype(int))
    thresh = float(args.get("THRESH_BP", "30"))
    with np.load(TAPE) as z:
        price = z["price"]
        arb = z["arb_price"].astype(float)
        vol = z["volume"] if "volume" in z.files else None
        t0 = float(np.asarray(z["t0"]).ravel()[0])
        step = float(np.asarray(z["block_s"]).ravel()[0])
    px = price[:, 1].astype(float) if price.ndim == 2 else price.astype(float)
    t = t0 + step * np.arange(len(px))
    with np.load(PYTH) as z:
        pts, pp = z["ts"].astype(float), z["price"].astype(float)
    with np.load(CRVUSD) as z:
        q = z["q"].astype(float)
    j = np.searchsorted(pts, t, side="right") - 1
    ok = j >= 0
    pyth = np.where(ok, pp[np.clip(j, 0, None)], np.nan)
    stale = np.where(ok, t - pts[np.clip(j, 0, None)], np.nan)
    dev = (px / pyth - 1) * 1e4
    print(f"tape {utc(t[0])} .. {utc(t[-1])}, {len(t)} slots; pyth reports {len(pts)}")
    # whole-window extremes, by day
    day = ((t - t[0]) // 86400).astype(int)
    absdev = np.nan_to_num(np.abs(dev))
    dmax = np.zeros(day.max() + 1)
    np.maximum.at(dmax, day, absdev)
    top = np.argsort(dmax)[::-1][:12]
    print("\nlargest daily max |Binance tape / Pyth - 1| over the whole window:")
    for d in sorted(top):
        k = np.flatnonzero(day == d)
        i = k[np.argmax(absdev[k])]
        print(f"  {utc(t[k[0]])[:10]}  max {dmax[d]:8.1f} bp at {utc(t[i])}  tape {px[i]:9.2f}  pyth {pyth[i]:9.2f}  "
              f"pyth age {stale[i]:5.0f} s  q {q[i]:.5f}")
    m = (t >= lo) & (t < hi)
    print(f"\nhourly in {utc(lo)} .. {utc(hi)}: max |dev| bp, mean dev bp, max pyth age s, mean q-1 bp, volume")
    hour = ((t[m] - lo) // 3600).astype(int)
    for h in np.unique(hour):
        k = np.flatnonzero(m)[hour == h]
        v = float(np.nansum(vol[k])) if vol is not None and vol.ndim == 1 else float("nan")
        flag = "  <==" if np.nanmax(np.abs(dev[k])) > thresh else ""
        print(f"  {utc(lo + 3600 * h)}  {np.nanmax(np.abs(dev[k])):8.1f} {np.nanmean(dev[k]):+8.1f} "
              f"{np.nanmax(stale[k]):6.0f} {np.mean(q[k] - 1) * 1e4:+7.1f} {v:12.1f}{flag}")
    bad = m & (np.abs(dev) > thresh)
    if bad.any():
        idx = np.flatnonzero(bad)
        runs = np.split(idx, np.flatnonzero(np.diff(idx) > 300 // step) + 1)  # merge gaps < 5 min
        print(f"\nanomaly intervals (|dev| > {thresh:g} bp, gaps < 5 min merged):")
        for r in runs:
            print(f"  {utc(t[r[0]])} .. {utc(t[r[-1]])}  ({(t[r[-1]] - t[r[0]]) / 60:.0f} min, {len(r)} slots, "
                  f"max {np.max(np.abs(dev[r])):.0f} bp, epoch [{int(t[r[0]])}, {int(t[r[-1]]) + int(step)}))")
    else:
        print(f"\nno slot in the range exceeds {thresh:g} bp")


if __name__ == "__main__":
    main(dict(a.split("=", 1) for a in sys.argv[1:]))
