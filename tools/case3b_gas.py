"""Case 3b gas sensitivity on the validation hurdles: reference, cell 1 and cell 4 at gas 1.0 and 3.0 crvUSD/swap
(baseline 0.3 = the measured median; 1.0 ~ p75-p90 of recent swaps; 3.0 ~ the cost at the window's p90 base fee for a
1M-gas swap). Writes configs (mode write) or prints the paired results (mode report).

usage: /usr/bin/python3 -B -I tools/case3b_gas.py write ; (from curve-fx-optimization) uv run --no-sync python
       ../../tools/case3b_gas.py report
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
P15 = "[0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]"
ARMS = {"ref": "[0.006, 0.8, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]",
        "cell1": "[0.0055, 0.8, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, -3.0, 15.0, 0.0, 0.0, 0.0, 0.0]",
        "cell4": "[0.0055, 0.8, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, -4.0, 0.0, 0.0, 0.0, 0.005, 0.0]"}


def write() -> None:
    from make_case3b_configs import VALIDATION, write as w
    for arm, pp in ARMS.items():
        w(f"c3b_gas_{arm}", ["Case 3b gas sensitivity (tools/case3b_gas.py): gas 1.0 and 3.0 crvUSD/swap, validation "
                             "hurdles."],
          ['"pool.costs.gas_coin0" = [1.0, 3.0]', f'"pool.costs.entry_edge_bps" = {VALIDATION}'],
          [(f"policy_params = {P15}", f"policy_params = {pp}")], quiet=True)
    print("wrote", ", ".join(f"c3b_gas_{a}.toml" for a in ARMS))


def report() -> None:
    from case3b_stats import cells, fmt, paired, summary
    out = []
    base = {"ref": cells("c3b_val_flat")[(("policy_params.0", 0.006),)],
            "cell1": cells("c3b_val_top1")[(("policy_params.14", 0.0),)],
            "cell4": cells("c3b_val_top4")[(("policy_params.14", 0.0),)]}
    for gas in (0.3, 1.0, 3.0):
        g = base if gas == 0.3 else {a: cells(f"c3b_gas_{a}")[(("pool.costs.gas_coin0", gas),)] for a in ARMS}
        out.append(f"== gas {gas} crvUSD/swap: reference {summary(g['ref'])}")
        for a in ("cell1", "cell4"):
            out.append(f"   {a}: {summary(g[a])}  vs reference {fmt(paired(g[a], g['ref']))}")
    (ROOT / "study/runs/c3b_gas.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    write() if sys.argv[1] == "write" else report()
