"""Late-start signals: is the case 3b gain luck from a few early moments of this one path?

Each arm runs a selected cell's parameters. Before T0 its signal is a constant c chosen so that base_eff equals the
reference's 0.60% (base + peg_k * c = 0.006, below the knee and above any floor); from T0 on it is the real depeg.
The paired control uses the same parameters with the constant for the whole window. The two arms are therefore
bit-identical before T0, and the comparison measures what the depeg schedule earns from T0 to the end.

  cell 4 (base 0.55%, k -4, floor 0.50%):  c = -1.25 bp.  signal 8: T0 2025-09-01; 9: T0 2026-01-01; 10: constant
  cell 1 (base 0.55%, k -3, knee 15 bp):   c = -1.667 bp. signal 11: T0 2025-09-01; 12: T0 2026-01-01; 13: constant

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/make_signals_late.py
"""
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
OUT = ROOT / "study/policies/signals"
T0S = {"2025-09-01": int(np.datetime64("2025-09-01T00:00:00", "s").astype(int)),
       "2026-01-01": int(np.datetime64("2026-01-01T00:00:00", "s").astype(int))}


def write(i: int, t0: float, step: float, d: np.ndarray, note: str) -> str:
    with (OUT / f"signal_{i}.bin").open("wb") as f:
        f.write(np.array([t0, step], np.float64).tobytes())
        f.write(np.asarray(d, np.float32).tobytes())
    return f"signal_{i}.bin  {note}"


def main() -> None:
    with np.load(TAPE) as z:
        t0 = float(np.asarray(z["t0"]).ravel()[0])
        step = float(np.asarray(z["block_s"]).ravel()[0])
        q = z["oracle_live"].astype(float)
    t = t0 + step * np.arange(len(q))
    real = 1.0 - q
    lines = []
    for first, (base, k, cell) in ((8, (0.0055, -4.0, "cell 4")), (11, (0.0055, -3.0, "cell 1"))):
        c = (0.006 - base) / k
        for j, (lab, ts) in enumerate(T0S.items()):
            d = np.where(t < ts, c, real)
            lines.append(write(first + j, t0, step, d, f"{cell}: constant {1e4 * c:+.3f} bp (base_eff 0.60%) until "
                                                       f"{lab}, real depeg after"))
        lines.append(write(first + 2, t0, step, np.full(len(t), c), f"{cell}: constant {1e4 * c:+.3f} bp throughout "
                                                                    f"(base_eff 0.60%: the paired control)"))
    readme = OUT / "README.txt"
    readme.write_text(readme.read_text() + "\nLate-start signals (tools/make_signals_late.py):\n" +
                      "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
