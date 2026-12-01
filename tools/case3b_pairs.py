"""Case 3b: pairwise comparisons between the validated cells (does the knee or the floor add anything?), the LP vs YB
split, and the selection shrinkage from discovery to validation.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_pairs.py
output: study/runs/c3b_pairs.txt (also printed)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells, fmt, paired, stuck  # noqa: E402


def main() -> None:
    out: list[str] = []
    p = out.append
    c = {i: cells(f"c3b_val_top{i}")[(("policy_params.14", 0.0),)] for i in range(1, 6)}
    ref = cells("c3b_val_flat")[(("policy_params.0", 0.006),)]
    p("== Does the regime knee or the floor add anything? (validation, paired by hurdle)")
    p(f"   knee 15 bp vs linear, both base 0.55% k -3:       {fmt(paired(c[1], c[2]))}")
    p(f"   knee 25 bp vs linear, both base 0.55% k -2:       {fmt(paired(c[3], c[5]))}")
    p(f"   k -4 with floor 0.50% vs linear k -3 (no floor):  {fmt(paired(c[4], c[2]))}  "
      f"stuck {int(stuck(c[4]).sum())}/20 vs {int(stuck(c[2]).sum())}/20")
    p("")
    p("== LP side vs YB side (mean over validation hurdles, %/yr)")
    p(f"   {'':10s} {'YB APY':>7s} {'LP net':>7s} {'xcp gr':>7s} {'donated':>7s} {'vp apy':>7s}")
    for lab, x in [("reference", ref)] + [(f"cell {i}", c[i]) for i in range(1, 6)]:
        p(f"   {lab:10s} {100 * x['yb_apy'].mean():7.2f} {100 * x['apy_net'].mean():7.2f} "
          f"{100 * x['xcp_growth_apy'].mean():7.2f} {100 * x['donated_apy'].mean():7.3f} {100 * x['apy'].mean():7.2f}")
    p("")
    disc = cells("c3b_disc_knee")[(("policy_params.0", 0.0055), ("policy_params.10", 15.0), ("policy_params.11", 0.0),
                                   ("policy_params.9", -3.0))]
    dref = cells("c3b_disc_flat")[(("policy_params.0", 0.006),)]
    p(f"== Selection shrinkage, top cell: discovery {100 * disc['yb_apy'].mean():.2f}% (vs ref "
      f"{100 * (disc['yb_apy'] - dref['yb_apy']).mean():+.2f} pt) -> validation {100 * c[1]['yb_apy'].mean():.2f}% "
      f"(vs ref {100 * (c[1]['yb_apy'] - ref['yb_apy']).mean():+.2f} pt)")
    (ROOT / "study/runs/c3b_pairs.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
