"""Case 3b extra checks on the validation runs: each selected cell vs the flat fee at its own base (the cleanest test
of 'cut only during depegs'), all hurdles and hurdles where neither is stuck; and what the schedules actually do to
the base fee (time share at each level, from the tape's oracle rate).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_extra.py
output: study/runs/c3b_extra.txt (also printed)
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells, fmt, paired, stuck  # noqa: E402
from case3b_validate import cell_params  # noqa: E402

TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"


def schedule(v: list[float], d: np.ndarray) -> np.ndarray:
    base, k, knee, k2, deep, floor = v[0], v[9], v[10] / 1e4, v[11], v[12], v[13]
    raw = base + k * d
    if knee > 0:
        raw = np.where(d >= knee, deep if deep > 0 else base + k * knee + k2 * (d - knee), raw)
    return np.clip(raw, max(1e-5, floor), v[2])


def main() -> None:
    out: list[str] = []
    p = out.append
    flat = cells("c3b_val_flat")
    with np.load(TAPE) as z:
        q = z["oracle_live"].astype(float)
    d = np.clip(1 - q, -0.05, 0.05)
    for i in range(1, 6):
        name = f"c3b_val_top{i}"
        v = cell_params(name)
        real = cells(name)[(("policy_params.14", 0.0),)]
        fb = flat[(("policy_params.0", v[0]),)]
        be = schedule(v, d)
        p(f"== cell {i}: base {100 * v[0]:.2f}% k {v[9]:+.0f} knee {v[10]:.0f}bp floor {100 * v[13]:.2f}%")
        p(f"   base fee actually used: = base {100 * np.mean(np.isclose(be, v[0])):.1f}% of the time; "
          f"below base {100 * np.mean(be < v[0] - 1e-9):.1f}%; at or under 0.10% {100 * np.mean(be <= 0.001):.2f}%; "
          f"min {100 * be.min():.3f}%; time-average {100 * be.mean():.3f}%")
        p(f"   vs flat at its own base ({100 * v[0]:.2f}%): {fmt(paired(real, fb))}")
        both = ~stuck(real) & ~stuck(fb)
        if both.sum() >= 3:
            dd = 100 * (real["yb_apy"][both] - fb["yb_apy"][both])
            p(f"     on the {int(both.sum())} hurdles where neither is stuck: {dd.mean():+.2f} pt, "
              f"wins {int((dd > 0).sum())}/{int(both.sum())}")
        else:
            p(f"     hurdles where neither is stuck: {int(both.sum())}")
        p(f"   stuck: cell {int(stuck(real).sum())}/20, flat {int(stuck(fb).sum())}/20")
    (ROOT / "study/runs/c3b_extra.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
