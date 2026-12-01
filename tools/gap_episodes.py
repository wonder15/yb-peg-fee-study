"""Locate tracking-loss episodes in replay traces: where |price_scale / CEX - 1| is largest, and what the market,
crvUSD and the pool's counters were doing. Used to check whether a counterfactual's large max_7d gap is a real
dynamic or an input artefact.

usage (from curve-fx-optimization):
  uv run --no-sync python ../../tools/gap_episodes.py RUN_DIR [RUN_DIR ...]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from depeg_buckets import load  # noqa: E402

DAY = 86400


def utc(t):
    return str(np.datetime64(int(t), "s"))


def main(runs: list[str]) -> None:
    for run in runs:
        s = load(Path(run))
        t, ps, px = s["t"], s["price_scale"], s["p_cex"]
        gap = ps / px - 1
        print(f"== {Path(run).name}: rows {len(t)}  {utc(t[0])} .. {utc(t[-1])}")
        print(f"   |gap| mean {100 * np.mean(np.abs(gap)):.3f}%  p99 {100 * np.percentile(np.abs(gap), 99):.2f}%  "
              f"max {100 * np.max(np.abs(gap)):.2f}%")
        # days with the largest mean |gap|
        day = ((t - t[0]) // DAY).astype(int)
        sums = np.bincount(day, weights=np.abs(gap))
        cnt = np.bincount(day)
        mean = sums / np.maximum(cnt, 1)
        worst = np.argsort(mean)[::-1][:8]
        print("   worst days (mean |gap|):")
        for d in sorted(worst):
            m = day == d
            i0, i1 = np.flatnonzero(m)[[0, -1]]
            print(f"     {utc(t[i0])[:10]}  mean |gap| {100 * mean[d]:6.2f}%  ETH {px[i0]:8.1f} -> {px[i1]:8.1f}  "
                  f"price_scale {ps[i0]:8.1f} -> {ps[i1]:8.1f}  trades {int(s['n_trades'][i1] - s['n_trades'][i0]):5d}  "
                  f"rebal {int(s['n_rebalances'][i1] - s['n_rebalances'][i0]):5d}")


if __name__ == "__main__":
    main(sys.argv[1:])
