"""Case 3J, step 3: the validation verdict. Case 1, case 2, the joint optimum J (and A if distinct) on the 20
validation hurdles at gas 0.3 crvUSD/swap: YB APY, TRD, stuck runs, paired differences, placebos, and the realised
outcome over the crvUSD path that occurred (cumulative YB growth, quarter by quarter, during depeg vs peg hours).

Inputs: study/runs/{c3j_val_case1, c3b_val_flat (0.60% = case 2), c3j_val_J, c3j_val_A}/{results.npz, trd.npz}.
usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3j_report.py
output: study/runs/c3j_validation.txt (also printed)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import RUNS, boot_ci, cells, fmt, grid, paired, sign_p, stuck  # noqa: E402
from case3j_select import TRD_KEYS, attach_trd  # noqa: E402

PLACEBO = {2.0: "shift +91 d", 3.0: "shift +182 d", 4.0: "shift +273 d", 5.0: "reversed", 6.0: "timed to ETH vol",
           7.0: "timed against ETH vol"}
QUARTERS = ["2025-03-24", "2025-07-01", "2025-10-01", "2026-01-01", "2026-04-01", "2026-07-01", "2026-10-01",
            "2026-11-10"]


def series(run: str, ordinals: np.ndarray) -> dict[str, np.ndarray]:
    with np.load(RUNS / run / "trd.npz") as z:
        return {k: z[k][ordinals] if z[k].ndim and z[k].shape[0] == len(z["yb_apy"]) else z[k] for k in z.files}


def arms() -> dict[str, tuple[str, dict, np.ndarray]]:
    """{label: (run, metric arrays by hurdle, ordinals in hurdle order)}."""
    out = {}
    for label, run, key in (("case 1", "c3j_val_case1", ()), ("case 2", "c3b_val_flat", (("policy_params.0", 0.006),)),
                            ("J", "c3j_val_J", (("policy_params.14", 0.0),)),
                            ("M", "c3j_val_M", (("policy_params.14", 0.0),)),
                            ("A", "c3j_val_A", (("policy_params.14", 0.0),))):
        if not (RUNS / run / "trd.npz").exists():
            continue
        attach_trd(run)
        coords, _ = grid(run)
        c = cells(run)[key]
        idx = [i for i, co in enumerate(coords) if all(co.get(k) == v for k, v in key)]
        idx = np.array(sorted(idx, key=lambda i: coords[i]["pool.costs.entry_edge_bps"]))
        out[label] = (run, c, idx)
    return out


def paired_key(a: dict, b: dict, key: str, scale: float = 1.0) -> dict:
    d = scale * (a[key] - b[key])
    lo, hi = boot_ci(d)
    w = int((d > 0).sum())
    return {"mean": float(d.mean()), "lo": lo, "hi": hi, "wins": w, "n": len(d), "p": sign_p(w, len(d))}


def main() -> None:
    A = arms()
    out: list[str] = []
    p = out.append
    p("== Case 3J VALIDATION: 20 hurdles never used for selection, gas 0.3 crvUSD/swap, paired by hurdle.")
    p(f"{'arm':8s} {'YB APY':>16s} {'YB at par':>9s} {'TRD mean bp':>12s} {'TRD p99 bp':>11s} {'worst bp':>9s} "
      f"{'hours >1%':>10s} {'stuck':>6s} {'LP net':>7s}")
    for lab, (_, c, _) in A.items():
        v = 100 * c["yb_apy"]
        p(f"{lab:8s} {v.mean():6.2f}% (sd {v.std(ddof=1):4.2f}) {100 * c['yb_apy_par'].mean():8.2f}% "
          f"{c['trd_mean_bp'].mean():9.1f}   {c['trd_p99_bp'].mean():9.1f}  {c['trd_max_bp'].mean():8.0f}  "
          f"{c['hours_over_100bp'].mean():9.0f}  {int(stuck(c).sum()):2d}/20 {100 * c['apy_net'].mean():6.2f}%")
    p("   (case 1's harness values the YB book at crvUSD = $1, so its YB APY equals its par APY; compare at par.)")
    p("")
    p("-- paired differences (row minus column), YB APY in pt; TRD in bp (negative = less discount = better)")
    for x, y in (("J", "case 2"), ("J", "case 1"), ("case 2", "case 1"), ("M", "case 2"), ("M", "case 1"),
                 ("A", "case 2"), ("J", "A")):
        if x in A and y in A:
            a, b = A[x][1], A[y][1]
            p(f"   {x} - {y}: YB {fmt(paired(a, b))}")
            p(f"   {'':{len(x) + len(y) + 3}s}  YB par {fmt(paired(a, b, 'yb_apy_par'))}")
            p(f"   {'':{len(x) + len(y) + 3}s}  TRD mean {fmt(paired_key(a, b, 'trd_mean_bp')).replace(' pt ', ' bp ')}")
            p(f"   {'':{len(x) + len(y) + 3}s}  TRD p99  {fmt(paired_key(a, b, 'trd_p99_bp')).replace(' pt ', ' bp ')}")
    if "J" in A:
        g = cells("c3j_val_J")
        real = A["J"][1]
        p("")
        p("-- J vs its placebos (same fee cuts at other times)")
        pls = []
        for s, lab in PLACEBO.items():
            pl = g[(("policy_params.14", s),)]
            pls.append(pl["yb_apy"])
            p(f"   vs {lab:22s} {fmt(paired(real, pl))}   (placebo {100 * pl['yb_apy'].mean():.2f}%, "
              f"stuck {int(stuck(pl).sum())}/20)")
        d = 100 * (real["yb_apy"] - np.vstack(pls).mean(axis=0))
        p(f"   vs mean of 6 placebos: {d.mean():+.2f} pt, wins {int((d > 0).sum())}/20")
    # Realised path: cumulative YB growth (mean over hurdles), by quarter, and depeg vs peg hours.
    p("")
    p("-- over the crvUSD path that occurred: YB growth by quarter (mean over the 20 hurdles, % not annualised)")
    S = {lab: series(run, idx) for lab, (run, _, idx) in A.items()}
    t = next(iter(S.values()))["t"]
    agg = next(iter(S.values()))["agg"]
    edges = [np.datetime64(q).astype("datetime64[s]").astype(np.int64) for q in QUARTERS]
    p(f"   {'quarter':24s} {'mean depeg':>10s} " + " ".join(f"{lab:>8s}" for lab in S))
    for a0, a1 in zip(edges[:-1], edges[1:]):
        i0, i1 = np.searchsorted(t, a0), min(np.searchsorted(t, a1), len(t) - 1)
        dep = 1e4 * (1 - agg[i0:i1]).mean()
        cols = " ".join(f"{100 * np.mean(S[lab]['yb_growth'][:, i1] / S[lab]['yb_growth'][:, i0] - 1):+7.2f}%"
                        for lab in S)
        p(f"   {str(a0.astype('datetime64[s]'))[:10]} .. {str(a1.astype('datetime64[s]'))[:10]} {dep:+8.1f}bp {cols}")
    dep = 1 - agg
    lr = {lab: np.diff(np.log(S[lab]["yb_growth"]), axis=1).mean(axis=0) for lab in S}
    hours_dep = dep[1:] > 0.0010
    p(f"-- YB log-growth earned in depeg hours (crvUSD < -10 bp, {100 * hours_dep.mean():.1f}% of hours) vs the rest, "
      f"annualised")
    for lab in S:
        a_dep = lr[lab][hours_dep].mean() * 24 * 365
        a_peg = lr[lab][~hours_dep].mean() * 24 * 365
        p(f"   {lab:8s} depeg hours {100 * a_dep:+7.2f}%/yr   other hours {100 * a_peg:+7.2f}%/yr")
    p("   (case 1's book is valued at crvUSD = $1, the others at the aggregator, so case 1's depeg-hour rate is not")
    p("    comparable; compare case 2 / J / A among themselves.)")
    p("-- where each schedule's gain over case 2 accrues: contribution to the annual log-growth gap, in pt")
    share = hours_dep.mean()
    for lab in ("J", "M", "A"):
        if lab not in S:
            continue
        d_dep = (lr[lab][hours_dep].mean() - lr["case 2"][hours_dep].mean()) * 24 * 365 * share
        d_peg = (lr[lab][~hours_dep].mean() - lr["case 2"][~hours_dep].mean()) * 24 * 365 * (1 - share)
        p(f"   {lab} - case 2: {100 * (d_dep + d_peg):+.2f} pt = depeg hours {100 * d_dep:+.2f} + other hours "
          f"{100 * d_peg:+.2f} ({100 * d_dep / (d_dep + d_peg):.0f}% of the gain in the {100 * share:.1f}% of "
          f"hours with a depeg)")
    (RUNS / "c3j_validation.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
