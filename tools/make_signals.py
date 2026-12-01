"""Signal files for report_lean_peg2 (signal_id >= 1): one float32 per 12 s slot after a {t0, step} float64 header.

The point is the placebo test: does the depeg-scaled fee help because of WHEN it cuts the fee (during depegs), or
only because it cuts the fee on average? Each placebo has the same distribution of values as the real depeg signal,
so the same average fee cut, but different timing.

  1  real depeg 1 - q from the tape's rate oracle (oracle_live). Identity check against signal 0 (driver_ratio),
     which reads the oracle through the harness' cache rule; values may differ slightly where the cache is stale
  2  placebo: the real depeg signal shifted forward by 91 days (circular over the window)
  3  placebo: shifted by 182 days
  4  placebo: shifted by 273 days
  5  placebo: time-reversed
  6  placebo: ETH-volatility timing. The real depeg's sorted values reassigned by rank of trailing 24 h ETH realised
     volatility (the deepest depeg value goes to the most volatile hour), hour by hour. Tests whether a cut timed to
     volatility does as well as one timed to the depeg (the two are correlated)
  7  placebo: ETH-volatility timing, anti: same values, deepest depeg value goes to the calmest hour

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/make_signals.py
output: study/policies/signals/signal_{1..7}.bin, study/policies/signals/README.txt
"""
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
OUT = ROOT / "study/policies/signals"
DAY_SLOTS = 86400 // 12


def write(i: int, t0: float, step: float, d: np.ndarray, note: str, readme: list[str]) -> None:
    path = OUT / f"signal_{i}.bin"
    with path.open("wb") as f:
        f.write(np.array([t0, step], np.float64).tobytes())
        f.write(np.asarray(d, np.float32).tobytes())
    readme.append(f"signal_{i}.bin  {note}  (mean {1e4 * d.mean():+.2f} bp, p1 {1e4 * np.quantile(d, 0.99):+.1f} bp "
                  f"downside, share > 10 bp {100 * np.mean(d > 0.001):.1f}%)")


def by_rank(values: np.ndarray, key_hourly: np.ndarray, hours: np.ndarray, deepest_to_highest: bool) -> np.ndarray:
    """Reassign the hourly means of `values` by the rank of `key_hourly`, keeping the within-hour pattern flat."""
    n = len(key_hourly)
    hv = np.bincount(hours, values, n) / np.maximum(np.bincount(hours, minlength=n), 1)
    order_v = np.argsort(hv)                       # ascending depeg (most negative = upside first)
    order_k = np.argsort(key_hourly if deepest_to_highest else -key_hourly)
    out_h = np.empty(n)
    out_h[order_k] = hv[order_v]
    return out_h[hours]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with np.load(TAPE) as z:
        t0 = float(np.asarray(z["t0"]).ravel()[0])
        step = float(np.asarray(z["block_s"]).ravel()[0])
        q = z["oracle_live"].astype(float)
        price = z["price"]
    px = (price[:, 1] if price.ndim == 2 else price).astype(float)
    d = 1.0 - q
    n = len(d)
    readme = ["report_lean_peg2 signal files: header float64 {t0, step}, then float32 per slot. d > 0 = downside depeg.",
              f"t0 = {t0:.0f}, step = {step:.0f} s, {n} slots. Made by tools/make_signals.py.", ""]
    write(1, t0, step, d, "real depeg 1 - oracle_live", readme)
    for i, days in ((2, 91), (3, 182), (4, 273)):
        write(i, t0, step, np.roll(d, days * DAY_SLOTS), f"placebo: real depeg shifted +{days} days (circular)", readme)
    write(5, t0, step, d[::-1].copy(), "placebo: real depeg time-reversed", readme)
    hours = ((np.arange(n) * step) // 3600).astype(int)
    r = np.diff(np.log(px), prepend=np.log(px[0]))
    nh = hours.max() + 1
    var_h = np.bincount(hours, r * r, nh)
    trailing = np.convolve(var_h, np.ones(24), mode="full")[:nh]   # trailing 24 h realised variance
    write(6, t0, step, by_rank(d, trailing, hours, True),
          "placebo: depeg values re-timed to ETH volatility (deepest -> most volatile hour)", readme)
    write(7, t0, step, by_rank(d, trailing, hours, False),
          "placebo: depeg values re-timed against ETH volatility (deepest -> calmest hour)", readme)
    hv = np.bincount(hours, d, nh) / np.maximum(np.bincount(hours, minlength=nh), 1)
    readme.append("")
    readme.append(f"correlation of hourly real depeg with trailing 24 h ETH realised variance: "
                  f"{np.corrcoef(hv, trailing)[0, 1]:+.3f}")
    (OUT / "README.txt").write_text("\n".join(readme) + "\n")
    print("\n".join(readme))


if __name__ == "__main__":
    main()
