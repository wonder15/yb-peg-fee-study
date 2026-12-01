"""Case 3J, post-hoc (labelled exploratory, not pre-registered): two middle points of the Pareto frontier validated
on the same 20 hurdles, M (base 0.575%, k -4, floor 0.50%) and cell 4 of case 3b (base 0.55%, k -4, floor 0.50%),
vs case 2 and J: YB APY, TRD, stuck, and the placebo gap (both were run with the six placebo signals).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3j_middle.py -> study/runs/c3j_middle.txt
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import RUNS, cells, fmt, paired, stuck  # noqa: E402
from case3j_report import arms, paired_key  # noqa: E402
from case3j_select import attach_trd  # noqa: E402

REAL = (("policy_params.14", 0.0),)


def main() -> None:
    out = []
    p = out.append
    A = arms()
    ref = A["case 2"][1]
    for lab, run in (("M  0.575% k-4 fl0.50", "c3j_val_M"), ("C4 0.550% k-4 fl0.50", "c3b_val_top4")):
        attach_trd(run)
        g = cells(run)
        c = g[REAL]
        p(f"{lab}: YB {100 * c['yb_apy'].mean():.2f}% (par {100 * c['yb_apy_par'].mean():.2f}%), TRD mean "
          f"{c['trd_mean_bp'].mean():.1f} bp, p99 {c['trd_p99_bp'].mean():.0f} bp, hours>1% "
          f"{c['hours_over_100bp'].mean():.0f}, stuck {int(stuck(c).sum())}/20")
        p(f"   vs case 2: YB {fmt(paired(c, ref))}")
        p(f"              TRD mean {fmt(paired_key(c, ref, 'trd_mean_bp')).replace(' pt ', ' bp ')}")
        p(f"              TRD p99  {fmt(paired_key(c, ref, 'trd_p99_bp')).replace(' pt ', ' bp ')}")
        pls = np.vstack([g[(("policy_params.14", s),)]["yb_apy"] for s in (2.0, 3.0, 4.0, 5.0, 6.0, 7.0)])
        d = 100 * (c["yb_apy"] - pls.mean(axis=0))
        p(f"   vs mean of 6 placebos: {d.mean():+.2f} pt, wins {int((d > 0).sum())}/20; best placebo "
          f"{100 * pls.mean(axis=1).max():.2f}%")
    (RUNS / "c3j_middle.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
