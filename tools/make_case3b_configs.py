"""Configs for case 3b: the higher-fidelity test of the depeg-scaled fee (Wonder, 2026-11-30, second round).

Pre-registered design (written before any case 3b result):
- Evaluator: study/policies/report_lean_peg2.hpp (15 params). Everything else is case 2 (vote 1525 + current YB).
- Realistic arbitrage gas: gas_coin0 = 0.3 crvUSD per swap in every run (on-chain: median 0.26 crvUSD per swap tx
  over 119 recent swaps; base fee over the window: median 0.175 gwei; tools/onchain_gas.py, onchain_basefee.py).
- Path variants: the arbitrageur's entry hurdle. DISCOVERY: 20 hurdles 1.000, 1.050, ..., 1.950 bp. VALIDATION: 20
  different hurdles 1.025, 1.075, ..., 1.975 bp. Cells are chosen on discovery only; reported effects come from
  validation only.
- Reference: case 2 design (base 0.60%, no depeg term) under the same gas and variants.
- Discovery grids (all x 20 hurdles):
    lin   base {0.55, 0.60, 0.65}% x peg_k {-1, -2, -3, -4} x fee_floor {none, 0.45%, 0.50%}          36 cells
    knee  base {0.55, 0.60, 0.65}% x peg_k {-2, -3, -4} x knee {15, 25, 40} bp x peg_k2 {0, +4}      54 cells
          (Wonder's regime idea: slope peg_k below the knee; beyond it the cut stops (k2 0) or reverses (+4))
    flat  base {0.500, 0.525, ..., 0.650}%, no depeg term                                              7 cells
    drv   case 2 with the peg-aware price driver (driver_crvusd = 1)                                    1 cell
- Validation (20 new hurdles): the reference, the flat grid, the driver arm, the top 5 depeg cells by discovery mean
  YB APY, and for each of those 5 the six placebo signals (study/policies/signals: shifted +91/182/273 days,
  reversed, re-timed to ETH volatility and against it). Placebos have the same values, so the same average fee
  cut, at different times. Validation configs are written by tools/case3b_select.py after discovery.

usage: /usr/bin/python3 -B -I tools/make_case3b_configs.py   -> study/configs/c3b_*.toml (diffs printed)
"""
from __future__ import annotations

import difflib
from pathlib import Path

CFG = Path(__file__).resolve().parents[1] / "study/configs"
BASE = "case2_repro.toml"
P9 = "[0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0]"
P15 = "[0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]"
NAMES = ('"report_lifetime_s"]',
         '"report_lifetime_s", "peg_k", "knee_bp", "peg_k2", "deep_fee", "fee_floor", "signal_id"]')
METRICS = ('"pool_nav_vs_hold", "arb_pnl_coin0", "lp_fee_coin0", "apy", "apy_net", "trades", "n_rebalances", '
           '"max_7d_rel_price_diff", "avg_rel_price_diff", "tw_avg_pool_fee", "donated_apy", "xcp_growth_apy", '
           '"step_cost_apy", "step_gain_apy", "net_step_cost_apy", "fee_xcp_apy", "arb_take_apy", "fee_coin0_apy", '
           '"oracle_refreshes", "yb_apy", "yb_apy_gm60", "yb_apy_gm60_worst", "yb_apy_par", "yb_final_growth", '
           '"yb_external_max_drawdown_hourly", "yb_releverage_trades", "yb_levamm_profit_coin0", "early_stop_ts", '
           '"elapsed_ms"')
DISCOVERY = "[" + ", ".join(f"{1.0 + 0.05 * i:.3f}" for i in range(20)) + "]"
VALIDATION = "[" + ", ".join(f"{1.025 + 0.05 * i:.3f}" for i in range(20)) + "]"
GAS = 0.3


def common(run_id: str, gas: float) -> list[tuple[str, str]]:
    return [
        ('id = "case2-repro-team-config"', f'id = "{run_id}"'),
        ("build/report-lean/arb_evaluator_f64", "build/report-lean-peg2/arb_evaluator_f64"),
        ('id = "report_lean"', 'id = "report_lean_peg2"'),
        ('header = "../../curve-fx-sim/twocrypto-cpp/include/pools/twocrypto_fx/policies/report_lean.hpp"',
         'header = "../policies/report_lean_peg2.hpp"'),
        NAMES,
        (f"policy_params = {P9}", f"policy_params = {P15}"),
        ("batch_size = 1\nworkers = 1", "batch_size = 1\nworkers = 8"),
        ("gas_coin0 = 0.0", f"gas_coin0 = {gas}"),
    ]


def write(name: str, header: list[str], axes: list[str], extra: list[tuple[str, str]] | None = None,
          gas: float = GAS, quiet: bool = False) -> Path:
    src = (CFG / BASE).read_text()
    out = src
    for old, new in common(name.replace("_", "-"), gas) + (extra or []):
        if out.count(old) != 1:
            raise SystemExit(f"{name}: {old!r} matches {out.count(old)} times")
        out = out.replace(old, new)
    lines = out.splitlines()
    k = next(i for i, ln in enumerate(lines) if ln.startswith("metric_fields = "))
    lines[k] = f"metric_fields = [{METRICS}]"
    out = "".join(f"# {h}\n" for h in header) + "#\n" + "\n".join(lines) + "\n"
    if axes:
        out = out.rstrip("\n") + "\n\n[candidate.axes]\n" + "".join(f"{a}\n" for a in axes)
    path = CFG / f"{name}.toml"
    path.write_text(out)
    if not quiet:
        diff = [d for d in difflib.unified_diff(src.splitlines(), out.splitlines(), lineterm="", n=0)
                if d[:1] in "+-" and not d.startswith(("+++", "---", "+#"))]
        print(f"== {name}.toml")
        for d in diff:
            print("   " + d[:170])
    return path


def main() -> None:
    hdr = ["Case 3b discovery (design pre-registered in tools/make_case3b_configs.py). Gas 0.3 crvUSD per swap,",
           "20 discovery hurdles."]
    write("c3b_disc_lin", hdr + ["Linear depeg cut with an optional floor."],
          ['"policy_params.0" = [0.0055, 0.006, 0.0065]', '"policy_params.9" = [-1.0, -2.0, -3.0, -4.0]',
           '"policy_params.13" = [0.0, 0.0045, 0.005]', f'"pool.costs.entry_edge_bps" = {DISCOVERY}'])
    write("c3b_disc_knee", hdr + ["Regime knee: slope peg_k below knee_bp; beyond it the cut stops (peg_k2 0) or "
                                  "reverses (peg_k2 +4)."],
          ['"policy_params.0" = [0.0055, 0.006, 0.0065]', '"policy_params.9" = [-2.0, -3.0, -4.0]',
           '"policy_params.10" = [15.0, 25.0, 40.0]', '"policy_params.11" = [0.0, 4.0]',
           f'"pool.costs.entry_edge_bps" = {DISCOVERY}'])
    write("c3b_disc_flat", hdr + ["Flat base fee (no depeg term), fine steps. Includes the reference (0.60%)."],
          ['"policy_params.0" = [0.005, 0.00525, 0.0055, 0.00575, 0.006, 0.00625, 0.0065]',
           f'"pool.costs.entry_edge_bps" = {DISCOVERY}'])
    write("c3b_disc_drv", hdr + ["Case 2 with the peg-aware price-scale driver (driver_crvusd = 1)."],
          [f'"pool.costs.entry_edge_bps" = {DISCOVERY}'],
          [("arb_settle_offset_s = 1, driver_crvusd = 0", "arb_settle_offset_s = 1, driver_crvusd = 1")])
    write("c3b_identity", ["Case 3b evaluator identity checks at gas 0, hurdle 1.5: row 0 (unscheduled) must equal",
                           "case2_repro; row 1 (peg_k -2) must equal g3_peg_aware_k_x_base ordinal 16 (report_lean_peg)."],
          ['"policy_params.9" = [0.0, -2.0]'], gas=0.0, quiet=True)
    write("c3b_identity_sig", ["Case 3b signal-file check at gas 0, hurdle 1.5: peg_k -2 with signal 1 (1 - oracle_live",
                               "from the tape) vs signal 0 (the harness' cached rate). Close, not necessarily equal."],
          ['"policy_params.9" = [-2.0]', '"policy_params.14" = [0.0, 1.0]'], gas=0.0, quiet=True)


if __name__ == "__main__":
    main()

