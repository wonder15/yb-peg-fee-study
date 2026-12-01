"""How each validated schedule's base fee actually moved over the window: time share at the floor, mean base fee,
and the fee it would charge at today's depeg. Uses the real depeg signal (1 - crvUSD aggregator, tape oracle_live;
study/policies/signals/signal_1.bin) and the same formula as report_lean_peg2.hpp base_eff.

usage: (from curve-fx-optimization) uv run --no-sync python ../../tools/schedule_occupancy.py
output: study/runs/c3j_occupancy.txt
"""
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = (1793304000, 1793347200)
ARMS = {"case 2": (0.006, 0.0, 0.0), "J": (0.006, -1.0, 0.005), "M": (0.00575, -4.0, 0.005),
        "cell 4": (0.0055, -4.0, 0.005), "A": (0.0055, -3.0, 0.0)}


def base_eff(d: np.ndarray, base: float, k: float, floor: float) -> np.ndarray:
    return np.clip(base + k * np.clip(d, -0.05, 0.05), max(1e-5, floor), 0.02)


def main() -> None:
    raw = (ROOT / "study/policies/signals/signal_1.bin").read_bytes()
    t0, step = np.frombuffer(raw[:16], np.float64)
    d = np.frombuffer(raw[16:], np.float32).astype(float)
    t = t0 + step * np.arange(len(d))
    d = d[~((t >= EXCLUDED[0]) & (t < EXCLUDED[1]))]
    out = [f"real depeg over the window: mean {1e4 * d.mean():+.2f} bp; share of time > 0 {100 * (d > 0).mean():.0f}%, "
           f"> 2 bp {100 * (d > 2e-4).mean():.0f}%, > 10 bp {100 * (d > 1e-3).mean():.1f}%",
           f"{'arm':8s} {'mean base fee':>13s} {'at floor':>9s} {'below 0.60%':>11s} {'at -21 bp':>10s} {'at -35 bp':>10s}"]
    for lab, (b, k, f) in ARMS.items():
        e = base_eff(d, b, k, f)
        fl = max(1e-5, f)
        out.append(f"{lab:8s} {100 * e.mean():12.3f}% {100 * np.mean(e <= fl + 1e-12) if f else 0:8.0f}% "
                   f"{100 * np.mean(e < 0.006 - 1e-12):10.0f}% {100 * base_eff(np.array([21e-4]), b, k, f)[0]:9.3f}% "
                   f"{100 * base_eff(np.array([35e-4]), b, k, f)[0]:9.3f}%")
    (ROOT / "study/runs/c3j_occupancy.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
