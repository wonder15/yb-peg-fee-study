"""Case 3b late-start test: write configs (mode write) or report (mode report). See tools/make_signals_late.py.

Arms (20 validation hurdles each, gas 0.3): cell 4 x signals {8, 9, 10}; cell 1 x signals {11, 12, 13}.
Before T0 each arm equals the reference fee (0.60%) bit for bit; the control keeps 0.60% throughout. The whole-window
YB APY difference is also shown re-annualised over T0 .. end (diff x window years / post-T0 years).

usage: /usr/bin/python3 -B -I tools/case3b_late.py write ; (from curve-fx-optimization)
       uv run --no-sync python ../../tools/case3b_late.py report
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
P15 = "[0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]"
CELLS = {"cell4": ("[0.0055, 0.8, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, -4.0, 0.0, 0.0, 0.0, 0.005, 0.0]",
                   (8.0, 9.0, 10.0)),
         "cell1": ("[0.0055, 0.8, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, -3.0, 15.0, 0.0, 0.0, 0.0, 0.0]",
                   (11.0, 12.0, 13.0))}
START, END = 1742774400, 1794182388
T0 = {0: ("2025-09-01", 1756684800), 1: ("2026-01-01", 1767225600)}


def write() -> None:
    from make_case3b_configs import VALIDATION, write as w
    for name, (pp, sig) in CELLS.items():
        w(f"c3b_late_{name}", ["Case 3b late-start test (tools/case3b_late.py, tools/make_signals_late.py)."],
          [f'"policy_params.14" = [{", ".join(str(s) for s in sig)}]', f'"pool.costs.entry_edge_bps" = {VALIDATION}'],
          [(f"policy_params = {P15}", f"policy_params = {pp}")], quiet=True)
    print("wrote c3b_late_cell4.toml, c3b_late_cell1.toml")


def report() -> None:
    import numpy as np
    from case3b_stats import cells, fmt, paired, summary
    out = []
    years = (END - START) / (365 * 86400)
    for name, (_pp, sig) in CELLS.items():
        g = cells(f"c3b_late_{name}")
        ctrl = g[(("policy_params.14", sig[2]),)]
        out.append(f"== {name}: control (0.60% throughout, via the same code) {summary(ctrl)}")
        for j, s in enumerate(sig[:2]):
            arm = g[(("policy_params.14", s),)]
            r = paired(arm, ctrl)
            lab, ts = T0[j]
            post = (END - ts) / (365 * 86400)
            out.append(f"   schedule on from {lab}: {summary(arm)}  vs control {fmt(r)}")
            out.append(f"      re-annualised over {lab} .. end ({post:.2f} y): {r['mean'] * years / post:+.2f} pt/yr "
                       f"[{r['lo'] * years / post:+.2f}, {r['hi'] * years / post:+.2f}]")
        ref = cells("c3b_val_flat")[(("policy_params.0", 0.006),)]
        same = bool(np.allclose(ctrl["yb_apy"], ref["yb_apy"], rtol=0, atol=1e-6))
        out.append(f"   control vs the plain reference (flat 0.60%): identical within 1e-6: {same}; "
                   f"{fmt(paired(ctrl, ref))}")
    (ROOT / "study/runs/c3b_late.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    write() if sys.argv[1] == "write" else report()
