"""Case 3b diagnostics before validation: (1) are 'knee' cells identical to the linear cell (would mean the depeg
signal the fee sees never crosses the knee)? (2) what does the fee's depeg signal (driver_ratio: the harness' cached
crvUSD rate) look like vs the tape's live rate? (3) when do the top cells get stuck, and in which direction?

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_diag.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells  # noqa: E402

TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"


def cached_rate() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Replay OracleRate.preview with no own writes: what a touch reads (the other writers' cache unless older than
    the age limit, then the live value). Lower bound on staleness: this run's own refreshes are ignored."""
    with np.load(TAPE) as z:
        live = z["oracle_live"].astype(float)
        cached = z["oracle_cached"].astype(float)
        cts = z["oracle_cached_ts"].astype(float)
        rule = z["oracle_rule"].astype(float)
        t0 = float(np.asarray(z["t0"]).ravel()[0])
    t = t0 + 12 * np.arange(len(live))
    limit = np.where(np.abs(cached - 1) <= rule[2], rule[0], rule[1])
    read = np.where(t - cts > limit, live, cached)
    return t, live, read


def main() -> None:
    lin = cells("c3b_disc_lin")
    knee = cells("c3b_disc_knee")
    a = lin[(("policy_params.0", 0.0055), ("policy_params.13", 0.0), ("policy_params.9", -3.0))]
    for kb in (15.0, 25.0, 40.0):
        b = knee[(("policy_params.0", 0.0055), ("policy_params.10", kb), ("policy_params.11", 0.0),
                  ("policy_params.9", -3.0))]
        same = [k for k in a if k != "hurdle" and np.array_equal(a[k], b[k])]
        print(f"lin base 0.55 k -3 vs knee {kb:.0f} bp k2 0: {len(same)}/{len(a) - 1} metric columns bit-identical; "
              f"trades {a['trades'][:3]} vs {b['trades'][:3]}")
    t, live, read = cached_rate()
    d_live, d_read = 1e4 * (1 - live), 1e4 * (1 - read)
    print(f"\nfee depeg signal (cached-rate read, bp): p99 {np.quantile(d_read, 0.99):.1f}  p99.9 "
          f"{np.quantile(d_read, 0.999):.1f}  max {d_read.max():.1f}; share > 15 bp {100 * np.mean(d_read > 15):.2f}%, "
          f"> 25 bp {100 * np.mean(d_read > 25):.2f}%, > 40 bp {100 * np.mean(d_read > 40):.2f}%")
    print(f"live rate depeg (bp):                     p99 {np.quantile(d_live, 0.99):.1f}  p99.9 "
          f"{np.quantile(d_live, 0.999):.1f}  max {d_live.max():.1f}; share > 15 bp {100 * np.mean(d_live > 15):.2f}%, "
          f"> 25 bp {100 * np.mean(d_live > 25):.2f}%, > 40 bp {100 * np.mean(d_live > 40):.2f}%")
    with np.load(TAPE) as z:
        q = z["oracle_live"]
    print(f"oracle_live vs crvUSD/USDC trading rate: the aggregator is a smoothed rate; tape has {len(q)} slots")
    # stuck timing in the top cell vs the reference: use metric early_stop_ts? Not set (early stop off). Report
    # max 7-day gap per hurdle and YB, and the same for the reference.
    flat = cells("c3b_disc_flat")
    ref = flat[(("policy_params.0", 0.006),)]
    top = knee[(("policy_params.0", 0.0055), ("policy_params.10", 15.0), ("policy_params.11", 0.0),
                ("policy_params.9", -3.0))]
    print("\nper hurdle: max 7d gap / YB APY / trades / net step cost")
    for i, h in enumerate(top["hurdle"]):
        print(f"  {h:.3f} bp  top cell {100 * top['max_7d_rel_price_diff'][i]:5.1f}% {100 * top['yb_apy'][i]:6.2f}% "
              f"{top['trades'][i]:6.0f} {100 * top['net_step_cost_apy'][i]:6.2f}  | reference "
              f"{100 * ref['max_7d_rel_price_diff'][i]:5.1f}% {100 * ref['yb_apy'][i]:6.2f}% {ref['trades'][i]:6.0f} "
              f"{100 * ref['net_step_cost_apy'][i]:6.2f}")


if __name__ == "__main__":
    main()
