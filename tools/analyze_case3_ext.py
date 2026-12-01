"""Case 3 follow-ups: (1) the peg_k extension grid, (2) where the best case 3 cell earns its gain over case 2, by
crvUSD depeg regime (from the full traces), (3) the Feb 2026 subperiod, (4) a check of base_eff actually used.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/analyze_case3_ext.py
output: study/runs/case3_ext.txt (also printed)
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from analyze_case3 import by_hurdle, grid, paired, pct  # noqa: E402
from episode_ab import CRVUSD, EXCLUDED  # noqa: E402

RUNS = ROOT / "study/runs"
C3 = RUNS / "g3_peg_aware_k_x_base/trace16"   # base 0.60%, peg_k = -2, hurdle 1.5 bp
C2 = RUNS / "case2_repro/trace"
KEYS = ("t", "n_trades", "yb_growth", "yb_growth_par", "price_scale", "p_cex", "fee")


def load(trace_dir: Path) -> dict[str, np.ndarray]:
    cache = trace_dir / "case3_keys.npz"
    if cache.exists():
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    rows = json.loads(next(trace_dir.glob("*.trace.json")).read_text())
    s = {k: np.array([float(r[k]) for r in rows]) for k in KEYS}
    np.savez(cache, **s)
    return s


def depeg_at(t: np.ndarray) -> np.ndarray:
    with np.load(CRVUSD) as z:
        q, start = z["q"].astype(float), float(z["t0"])
    i = np.clip(((t - start) // 12).astype(int), 0, len(q) - 1)
    return (q[i] - 1) * 1e4


def section_ext(p) -> None:
    g = "r3_peg_aware_k_ext"
    coords, _ = grid(g)
    bases = sorted({c["policy_params.0"] for c in coords})
    ks = sorted({c["policy_params.9"] for c in coords})
    p("== peg_k extension (mean YB APY over 5 entry hurdles; paired vs peg_k = -2 at the same base fee)")
    p(f"{'base':>6s} " + "".join(f"{k:>9.1f}" for k in ks))
    for b in bases:
        p(f"{100 * b:5.2f}% " + "".join(
            f"{100 * by_hurdle(g, {'policy_params.0': b, 'policy_params.9': k})['yb_apy'].mean():8.2f}%" for k in ks))
    for b in bases:
        ref = by_hurdle(g, {"policy_params.0": b, "policy_params.9": -2.0})
        p(f"  base {100 * b:4.2f}%: " + "; ".join(
            f"k {k:+.0f} {paired(by_hurdle(g, {'policy_params.0': b, 'policy_params.9': k})['yb_apy'], ref['yb_apy'])[:9]}"
            for k in ks if k != -2.0))
    p("")


def section_regimes(p) -> None:
    a, b = load(C3), load(C2)
    if not np.array_equal(a["t"], b["t"]):
        raise SystemExit("trace timelines differ")
    t = a["t"]
    d = depeg_at(t)
    keep = np.ones(len(t), bool)
    for lo, hi in EXCLUDED:
        keep &= ~((t >= lo) & (t < hi))
    # Per trace step: log growth of YB value, trades; attribute each step to the depeg at its start
    lg = {n: np.diff(np.log(s["yb_growth"])) for n, s in (("c3", a), ("c2", b))}
    lgp = {n: np.diff(np.log(s["yb_growth_par"])) for n, s in (("c3", a), ("c2", b))}
    tr = {n: np.diff(s["n_trades"]) for n, s in (("c3", a), ("c2", b))}
    d0, k0 = d[:-1], keep[:-1] & keep[1:]
    years = (t[-1] - t[0]) / (365 * 86400)
    p("== Where case 3 (base 0.60%, peg_k -2) gains over case 2, by crvUSD depeg at the time (single path, hurdle 1.5)")
    p("   contribution = sum of log YB growth in that regime, annualised over the whole window (pt/yr); adds to total")
    p(f"{'depeg regime':>18s} {'time':>6s} | {'case 2':>8s} {'case 3':>8s} {'diff':>7s} | {'par diff':>8s} | "
      f"{'trades c2':>9s} {'c3':>7s}")
    for lo, hi, lab in ((-1e9, -50, "< -50 bp"), (-50, -25, "-50 .. -25 bp"), (-25, -10, "-25 .. -10 bp"),
                        (-10, -3, "-10 .. -3 bp"), (-3, 1e9, ">= -3 bp (≈ peg)")):
        m = k0 & (d0 >= lo) & (d0 < hi)
        c2v, c3v = 100 * lg["c2"][m].sum() / years, 100 * lg["c3"][m].sum() / years
        pd = 100 * (lgp["c3"][m].sum() - lgp["c2"][m].sum()) / years
        p(f"{lab:>18s} {100 * m.mean():5.1f}% | {c2v:+7.2f}  {c3v:+7.2f}  {c3v - c2v:+6.2f} | {pd:+7.2f}  | "
          f"{tr['c2'][m].sum():9.0f} {tr['c3'][m].sum():7.0f}")
    p("")
    # Feb 2026 subperiod
    lo, hi = np.datetime64("2026-01-25T00:00:00", "s").astype(int), np.datetime64("2026-02-24T00:00:00", "s").astype(int)
    i0, i1 = np.searchsorted(t, lo), np.searchsorted(t, hi)
    yrs = (t[i1] - t[i0]) / (365 * 86400)
    for key, lab in (("yb_growth", "YB"), ("yb_growth_par", "YB at par")):
        g2 = 100 * ((b[key][i1] / b[key][i0]) ** (1 / yrs) - 1)
        g3 = 100 * ((a[key][i1] / a[key][i0]) ** (1 / yrs) - 1)
        p(f"== Feb 2026 subperiod (25 Jan .. 24 Feb), {lab} annualised: case 2 {g2:+.2f}%  case 3 {g3:+.2f}%  "
          f"diff {g3 - g2:+.2f} pt; trades {b['n_trades'][i1] - b['n_trades'][i0]:.0f} vs "
          f"{a['n_trades'][i1] - a['n_trades'][i0]:.0f}")
    # Split of the total gain: periods of real depeg (< -10 bp) vs near peg (>= -3 bp, where peg_k = -2 moves the
    # fee by at most ~6-8 bp, so a gain there is mostly the different pool state carried over from earlier depegs)
    m_dep, m_peg = k0 & (d0 < -10), k0 & (d0 >= -3)
    tot = 100 * (lg["c3"][k0].sum() - lg["c2"][k0].sum()) / years
    p(f"== Total case 3 - case 2 on this path: {tot:+.2f} pt/yr, of which during depegs below -10 bp "
      f"({100 * m_dep.mean():.0f}% of the time) {100 * (lg['c3'][m_dep].sum() - lg['c2'][m_dep].sum()) / years:+.2f}, "
      f"near peg (>= -3 bp, {100 * m_peg.mean():.0f}% of the time) "
      f"{100 * (lg['c3'][m_peg].sum() - lg['c2'][m_peg].sum()) / years:+.2f}")
    p("")


def section_hurdles(p) -> None:
    p("== Single-run path noise: YB APY of each corner at each entry hurdle (1.0, 1.25, 1.5, 1.75, 2.0 bp)")
    for c in ("case1_first_propamm", "case2_repro", "nov21_policy1508_yb_current", "nov21_policy1525_yb_prop60"):
        v = by_hurdle(f"noise_{c}", {})["yb_apy"]
        p(f"  {c:32s} " + "  ".join(pct(x) for x in v))
    for lab, fixed in (("case 3 grid, base 0.60% k 0", {"policy_params.0": 0.006, "policy_params.9": 0.0}),
                       ("case 3 grid, base 0.60% k -2", {"policy_params.0": 0.006, "policy_params.9": -2.0})):
        v = by_hurdle("r3_peg_aware_k_x_base", fixed)["yb_apy"]
        p(f"  {lab:32s} " + "  ".join(pct(x) for x in v))
    p("")


def main() -> None:
    out: list[str] = []
    p = out.append
    section_hurdles(p)
    section_ext(p)
    section_regimes(p)
    (RUNS / "case3_ext.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
