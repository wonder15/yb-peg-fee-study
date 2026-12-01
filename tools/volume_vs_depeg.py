"""Wonder's question: for a given fee, does volume fall during depegs under the peg-aware 1525 policy?

Two measurements on the case 2 design (base 0.60%, peg_k = 0, hurdle 1.5 bp):
1. Observational, full window: trades per day binned by the crvUSD depeg at the time, next to ETH volatility in the
   same bins (depeg and ETH volatility move together, so a raw volume-vs-depeg slope confounds the two).
2. Causal: the episode A/B runs (study/runs/ep_case2_*), where the only difference between the two arms is the
   crvUSD rate from T0 on. Same market path, same fee settings.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/volume_vs_depeg.py
output: study/runs/volume_vs_depeg.txt (also printed)
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from episode_ab import CRVUSD, EPISODES, EXCLUDED, REAL_RUN, WINDOW_DAYS, series, ts, window  # noqa: E402

TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
BINS = ((-1e9, -50, "< -50 bp"), (-50, -25, "-50..-25"), (-25, -10, "-25..-10"), (-10, -3, "-10..-3"),
        (-3, 1e9, ">= -3 (peg)"))


def hourly_inputs():
    """Hourly crvUSD depeg (bp) and hourly ETH realised volatility (annualised %, from 12 s log returns)."""
    with np.load(TAPE) as z:
        price = z["price"]
        t0 = float(np.asarray(z["t0"]).ravel()[0])
    px = (price[:, 1] if price.ndim == 2 else price).astype(float)
    with np.load(CRVUSD) as z:
        q = z["q"].astype(float)
    t = t0 + 12 * np.arange(len(px))
    keep = np.ones(len(t), bool)
    for lo, hi in EXCLUDED:
        keep &= ~((t >= lo) & (t < hi))
    h = ((t - t[0]) // 3600).astype(int)
    r = np.diff(np.log(px), prepend=np.log(px[0]))
    n = h.max() + 1
    cnt = np.bincount(h, keep.astype(float), n)
    dep = np.bincount(h, np.where(keep, (q - 1) * 1e4, 0), n) / np.maximum(cnt, 1)
    var = np.bincount(h, np.where(keep, r * r, 0), n)
    vol = 100 * np.sqrt(var * 24 * 365)
    ok = cnt > 200
    return t[0] + 3600 * np.arange(n), dep, vol, ok


def main() -> None:
    out: list[str] = []
    p = out.append
    th, dep, vol, ok = hourly_inputs()
    rows = json.loads(next((REAL_RUN["case2"] / "trace").glob("*.trace.json")).read_text())
    tt = np.array([r["t"] for r in rows], float)
    nt = np.array([r["n_trades"] for r in rows], float)
    hi = np.clip(((tt - th[0]) // 3600).astype(int), 0, len(th) - 1)
    trades_h = np.zeros(len(th))
    np.add.at(trades_h, hi[1:], np.diff(nt))
    p("== 1. Observational, case 2 (1525, base 0.60%), full window: per-hour averages binned by the crvUSD depeg")
    p(f"{'depeg':>12s} {'hours':>6s} {'trades/day':>10s} {'ETH vol %/yr':>12s} {'trades/day at matched vol':>26s}")
    vq = np.quantile(vol[ok], [0, 0.25, 0.5, 0.75, 1.0])
    base = {}
    for lo, hi_, lab in BINS:
        m = ok & (dep >= lo) & (dep < hi_)
        # volatility-matched: average over ETH-vol quartiles of the per-quartile trade rate, weighted by the peg bin's
        # own quartile mix -> compare with the peg bin's rate at the same vol mix
        tr = 24 * trades_h[m].mean() if m.any() else np.nan
        p(f"{lab:>12s} {int(m.sum()):6d} {tr:10.1f} {np.median(vol[m]) if m.any() else np.nan:12.1f}", )
        base[lab] = m
    peg = base[">= -3 (peg)"]
    p("   volatility-matched comparison (each depeg bin vs peg hours in the same ETH-volatility quartile):")
    for lo, hi_, lab in BINS[:-1]:
        m = base[lab]
        ratios, w = [], []
        for a, b in zip(vq[:-1], vq[1:]):
            qm, qp = m & (vol >= a) & (vol <= b), peg & (vol >= a) & (vol <= b)
            if qm.sum() >= 5 and qp.sum() >= 5:
                ratios.append(trades_h[qm].mean() / max(trades_h[qp].mean(), 1e-9))
                w.append(qm.sum())
        if w:
            p(f"     {lab:>10s}: trades per hour / peg trades per hour at the same ETH vol = "
              f"{np.average(ratios, weights=w):.2f}")
    p("")
    p("== 2. Causal (episode A/B): same market and fee settings; only the crvUSD rate differs from T0 on")
    p(f"{'episode':28s} {'depeg mean/min':>15s} | {'case 1 (1508) trades real/$1':>28s} | {'case 2 (1525)':>14s}")
    for label, day, _kind in EPISODES:
        t0 = ts(day)
        t1 = t0 + WINDOW_DAYS * 86400
        r = {}
        for case in ("case1", "case2"):
            wa = window(series(REAL_RUN[case]), t0, t1)
            wb = window(series(ROOT / "study/runs" / f"ep_{case}_{day}"), t0, t1)
            r[case] = wa["trades"] / wb["trades"]
        m = (th >= t0) & (th < t1) & ok
        p(f"{label:28s} {dep[m].mean():+6.1f} / {dep[m].min():+6.0f} | {r['case1']:28.2f} | {r['case2']:14.2f}")
    (ROOT / "study/runs/volume_vs_depeg.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
