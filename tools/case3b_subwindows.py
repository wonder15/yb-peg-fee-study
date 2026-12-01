"""Is the case 3b gain spread over the window or concentrated? Quarter-by-quarter YB growth, cell vs reference, on
full traces: the best validated cell (cell 4: base 0.55%, peg_k -4, floor 0.50%, the one with mostly non-stuck runs)
and cell 1, against the reference, at three hurdles each (replayed here).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_subwindows.py
output: study/runs/c3b_subwindows.txt (also printed)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from fxopt.results import read_result_columns  # noqa: E402

RUNS = ROOT / "study/runs"
HURDLES = (1.025, 1.475, 1.925)
ARMS = {"reference": ("c3b_val_flat", {"0": 0.006}), "cell 1 (0.55 k-3 knee15)": ("c3b_val_top1", {"14": 0.0}),
        "cell 4 (0.55 k-4 floor .50)": ("c3b_val_top4", {"14": 0.0})}
QUARTERS = ["2025-03-24", "2025-07-01", "2025-10-01", "2026-01-01", "2026-04-01", "2026-07-01", "2026-10-01",
            "2026-11-10"]


def ordinal(run: str, fixed: dict, hurdle: float) -> int:
    r = read_result_columns(RUNS / run, metrics=("yb_apy",))
    for o in range(r.row_count):
        c = r.grid.candidate_at(o).payload
        pp = c["policy_params"]
        if all(abs(pp[int(k)] - v) < 1e-12 for k, v in fixed.items()) and \
                abs(c["pool"]["costs"]["entry_edge_bps"] - hurdle) < 1e-9:
            return o
    raise SystemExit(f"{run}: no candidate {fixed} at {hurdle}")


def trace(run: str, o: int) -> dict[str, np.ndarray]:
    out = RUNS / run / f"trace{o}"
    if not list(out.glob("*.trace.json")):
        subprocess.run(["uv", "run", "--no-sync", "fxopt", "shiftclick", str(RUNS / run), "--ordinal", str(o),
                        "--trace-interval", "25", "--output", str(out)], check=True, capture_output=True)
    cache = out / "sub_keys.npz"
    if cache.exists():
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    rows = json.loads(next(out.glob("*.trace.json")).read_text())
    s = {k: np.array([float(r[k]) for r in rows]) for k in ("t", "yb_growth", "price_scale", "p_cex")}
    np.savez(cache, **s)
    return s


def main() -> None:
    edges = [int(np.datetime64(q + "T00:00:00", "s").astype(int)) for q in QUARTERS]
    out: list[str] = []
    p = out.append
    series = {(a, h): trace(run, ordinal(run, fx, h)) for a, (run, fx) in ARMS.items() for h in HURDLES}
    p("Quarterly YB growth (%, not annualised), cell minus reference, at three validation hurdles")
    p(f"{'quarter':24s} " + "".join(f"{a + ' h' + str(h):>34s}" for a in list(ARMS)[1:] for h in HURDLES))
    for lo, hi in zip(edges[:-1], edges[1:]):
        lab = f"{np.datetime64(lo, 's').astype('datetime64[D]')}..{np.datetime64(hi, 's').astype('datetime64[D]')}"
        row = f"{lab:24s} "
        for a in list(ARMS)[1:]:
            for h in HURDLES:
                vals = []
                for arm in ("reference", a):
                    s = series[(arm, h)]
                    i0, i1 = np.searchsorted(s["t"], lo), min(np.searchsorted(s["t"], hi), len(s["t"]) - 1)
                    vals.append(100 * (s["yb_growth"][i1] / s["yb_growth"][max(i0 - 1, 0)] - 1))
                row += f"{vals[1] - vals[0]:+34.2f}"
        p(row)
    (RUNS / "c3b_subwindows.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
