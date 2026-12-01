"""Case 3b microstructure robustness: the hurdle dither only perturbs one market path slightly. Here the arbitrageur's
settlement price changes instead (pool.run.arb_settle_offset_s 0 or 2 s after the block, baseline 1 s): every trade
is priced off a different CEX tick, a larger perturbation of the same history. Reference, cell 1 and cell 4, 20
validation hurdles each, gas 0.3. Mode write -> configs; mode report -> paired results.

usage: /usr/bin/python3 -B -I tools/case3b_settle.py write ; (from curve-fx-optimization)
       uv run --no-sync python ../../tools/case3b_settle.py report
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_gas import ARMS, P15  # noqa: E402


def write() -> None:
    from make_case3b_configs import VALIDATION, write as w
    for arm, pp in ARMS.items():
        w(f"c3b_settle_{arm}", ["Case 3b settlement-offset robustness (tools/case3b_settle.py)."],
          ['"pool.run.arb_settle_offset_s" = [0.0, 2.0]', f'"pool.costs.entry_edge_bps" = {VALIDATION}'],
          [(f"policy_params = {P15}", f"policy_params = {pp}")], quiet=True)
    print("wrote", ", ".join(f"c3b_settle_{a}.toml" for a in ARMS))


def report() -> None:
    from case3b_stats import cells, fmt, paired, summary
    out = []
    for off in (0.0, 2.0):
        g = {a: cells(f"c3b_settle_{a}")[(("pool.run.arb_settle_offset_s", off),)] for a in ARMS}
        out.append(f"== arb settles {off:.0f} s after the block: reference {summary(g['ref'])}")
        for a in ("cell1", "cell4"):
            out.append(f"   {a}: {summary(g[a])}  vs reference {fmt(paired(g[a], g['ref']))}")
    (ROOT / "study/runs/c3b_settle.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    write() if sys.argv[1] == "write" else report()
