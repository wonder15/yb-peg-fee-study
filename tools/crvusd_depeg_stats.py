"""How far crvUSD sat from $1 over the study window, from the finalist block tape (one row per 12 s slot).

Two series, both from data/market/primitives-d25-20250324-20261109/crvusd.npz as packed into the block tape:
  q            the Curve crvUSD/USDC rate: what the arbitrageur and the LevAMM actually trade at (arb_price = ETH/q)
  oracle_live  the YieldBasis crvUSD aggregator: what policy 1525 divides the USD report by for its fees
Prints the distribution of the depeg (q - 1, aggregator - 1) in bp, the time share beyond thresholds, a monthly table
and the share of time the depeg exceeds the case-2 base fee (60 bp) and the case-1 base fee (50 bp).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/crvusd_depeg_stats.py
"""
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / "curve-fx-sim/curve-fx-optimization/data/market"
PRIM = MARKET / "primitives-d25-20250324-20261109/crvusd.npz"
TAPE = MARKET / "binance/spot/blocks-20250324-d25-20261109/eth-d22-blocks-20250324-20261109.npz"


def pct(x, qs=(0.1, 1, 5, 25, 50, 75, 95, 99, 99.9)):
    return "  ".join(f"p{q:g}={np.nanpercentile(x, q):+.1f}" for q in qs)


def main() -> None:
    with np.load(PRIM) as z:
        prim = {k: z[k] for k in z.files}
    with np.load(TAPE) as z:
        tape = {k: z[k] for k in z.files if k in ("t0", "block_s", "oracle_live", "price", "arb_price")}
    q = prim["q"].astype(float)
    t0, dt = float(prim["t0"]), float(np.asarray(tape.get("block_s", 12.0)).ravel()[0])
    t = t0 + dt * np.arange(len(q))
    agg = tape["oracle_live"].astype(float)
    print(f"slots {len(q)}  {np.datetime64(int(t[0]), 's')} .. {np.datetime64(int(t[-1]), 's')}  (dt {dt:g} s)")
    for name, x in (("q: crvUSD/USDC (trading rate)", q), ("aggregator (policy 1525's rate)", agg)):
        d = (x - 1) * 1e4
        print(f"\n{name}: depeg bp  mean {np.nanmean(d):+.1f}  {pct(d)}")
        for th in (10, 25, 50, 60, 100):
            print(f"   share of time  < -{th:>3} bp: {np.mean(d < -th):7.2%}    > +{th:>3} bp: {np.mean(d > th):7.2%}")
    gap = (q - agg) * 1e4
    print(f"\nq - aggregator, bp: mean {np.nanmean(gap):+.2f}  {pct(gap)}")
    months = t.astype("datetime64[s]").astype("datetime64[M]")
    print("\nmonth      q mean bp   q p5    q p95   agg mean bp  share(q<-50bp)")
    for m in np.unique(months):
        k = months == m
        dq, da = (q[k] - 1) * 1e4, (agg[k] - 1) * 1e4
        print(f"{str(m):9s} {np.mean(dq):+9.1f} {np.percentile(dq, 5):+7.1f} {np.percentile(dq, 95):+7.1f} "
              f"{np.mean(da):+11.1f} {np.mean(dq < -50):12.1%}")


if __name__ == "__main__":
    main()
