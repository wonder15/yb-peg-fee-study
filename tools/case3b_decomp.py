"""Case 3b: where does the YB gain of the selected cells come from? (validation runs, mean over 20 hurdles)

YB value is a 2x-levered LP position managed by the LevAMM, so YB APY = f(LP return, LevAMM releverage profit,
donations). This prints, per cell and for the reference: LP side (apy_net, xcp growth, fee income, net step cost,
arb take, nav vs hold) and YB side (yb_apy, LevAMM profit, releverage trades), with paired differences. It also
splits every cell's runs into stuck / not stuck and reports the YB gain on the hurdles where neither run is stuck.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_decomp.py
output: study/runs/c3b_decomp.txt (also printed)
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells, fmt, paired, stuck  # noqa: E402

ROWS = (("yb_apy", "YB APY", 100), ("apy_net", "LP net APY", 100), ("xcp_growth_apy", "LP xcp growth", 100),
        ("fee_coin0_apy", "LP fee income", 100), ("net_step_cost_apy", "LP net step cost", 100),
        ("arb_take_apy", "arb take", 100), ("pool_nav_vs_hold", "LP NAV vs hold", 100),
        ("yb_levamm_profit_coin0", "LevAMM profit (crvUSD M)", 1e-6), ("yb_releverage_trades", "releverage trades", 1),
        ("trades", "arb trades", 1), ("avg_rel_price_diff", "mean tracking gap %", 100))


def main() -> None:
    out: list[str] = []
    p = out.append
    ref = cells("c3b_val_flat")[(("policy_params.0", 0.006),)]
    sel = [("cell 1: 0.55% k-3 knee 15bp", "c3b_val_top1"), ("cell 2: 0.55% k-3", "c3b_val_top2"),
           ("cell 3: 0.55% k-2 knee 25bp", "c3b_val_top3"), ("cell 4: 0.55% k-4 floor 0.50%", "c3b_val_top4"),
           ("cell 5: 0.55% k-2", "c3b_val_top5")]
    p(f"{'metric':28s} {'reference':>10s} " + "".join(f"{lab.split(':')[0]:>16s}" for lab, _ in sel))
    data = [cells(g)[(("policy_params.14", 0.0),)] for _, g in sel]
    for key, lab, sc in ROWS:
        p(f"{lab:28s} {sc * ref[key].mean():10.3f} " +
          "".join(f"{sc * c[key].mean():10.3f} ({sc * (c[key] - ref[key]).mean():+6.2f})"[:16].rjust(16) for c in data))
    p("")
    p("YB gain vs reference, all hurdles and restricted to hurdles where neither run is stuck:")
    for (lab, _g), c in zip(sel, data):
        both = ~stuck(c) & ~stuck(ref)
        line = f"  {lab:32s} all: {fmt(paired(c, ref))}"
        if both.sum() >= 3:
            d = 100 * (c["yb_apy"][both] - ref["yb_apy"][both])
            line += f" | not stuck ({int(both.sum())} hurdles): {d.mean():+.2f} pt, wins {int((d > 0).sum())}/{int(both.sum())}"
        else:
            line += f" | not stuck: only {int(both.sum())} hurdles"
        p(line)
    p("")
    p("LP net APY gain vs reference (LP side alone, before YB leverage):")
    for (lab, _g), c in zip(sel, data):
        p(f"  {lab:32s} {fmt(paired(c, ref, 'apy_net'))}")
    (ROOT / "study/runs/c3b_decomp.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    _ = np


if __name__ == "__main__":
    main()
