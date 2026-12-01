"""Write the phase 1 and case 3 study configs as textual edits of the two baseline configs, and print each diff.

Every derived config is its base config with only the listed substitutions (each must match exactly once) and a header
comment. usage: /usr/bin/python3 -B -I tools/make_phase_configs.py
"""
from __future__ import annotations

import difflib
from pathlib import Path

CFG = Path(__file__).resolve().parents[1] / "study/configs"
C1, C2 = "case1_first_propamm.toml", "case2_repro.toml"
P9 = "[0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0]"
CASE3 = [  # case 2 on the case 3 evaluator with peg_k appended (value set by the caller)
    ("build/report-lean/arb_evaluator_f64", "build/report-lean-peg/arb_evaluator_f64"),
    ('id = "report_lean"', 'id = "report_lean_peg"'),
    ('header = "../../curve-fx-sim/twocrypto-cpp/include/pools/twocrypto_fx/policies/report_lean.hpp"',
     'header = "../policies/report_lean_peg.hpp"'),
    ('"report_lifetime_s"]', '"report_lifetime_s", "peg_k"]'),
]

SPECS = {
    "p1_case2_driver_crvusd": (C2, [
        "Phase 1a: case 2 (vote 1525) with the price-scale driver also reading the real crvUSD price (harness option",
        "driver_crvusd = 1: the driver observes reports divided by the touch's crvUSD rate, as the fee terms do). On chain",
        "the 1525 driver counts crvUSD = $1; this is the one component still peg-unaware. Everything else is case 2.",
    ], [('id = "case2-repro-team-config"', 'id = "p1-case2-driver-crvusd"'),
        ("arb_settle_offset_s = 1, driver_crvusd = 0", "arb_settle_offset_s = 1, driver_crvusd = 1")]),
    "nov21_policy1508_yb_current": (C1, [
        "Nov 21 separation: the 1508 fee policy (case 1: peg-unaware, USD-report tape) with the YieldBasis settings that",
        "went live on Nov 21 (LevAMM rate 1.80% -> pool donation 0.90%, releverage fee 1.40%). Else case 1.",
    ], [('id = "case1-first-propamm-vote1508-yb60"', 'id = "nov21-policy1508-yb-current"'),
        ("donation_apy = 0.013", "donation_apy = 0.009"),
        ("yb_releverage_fee = 0.015\n", "yb_releverage_fee = 0.014\n"),
        ("yb_releverage_fee = 0.015 }", "yb_releverage_fee = 0.014 }")]),
    "nov21_policy1525_yb_prop60": (C2, [
        "Nov 21 separation: the 1525 fee policy (case 2: peg-aware) with the YieldBasis settings of proposal 60",
        "(LevAMM rate 2.60% -> pool donation 1.30%, releverage fee 1.50%). Else case 2.",
    ], [('id = "case2-repro-team-config"', 'id = "nov21-policy1525-yb-prop60"'),
        ("donation_apy = 0.009", "donation_apy = 0.013"),
        ("yb_releverage_fee = 0.014\n", "yb_releverage_fee = 0.015\n"),
        ("yb_releverage_fee = 0.014 }", "yb_releverage_fee = 0.015 }")]),
    "nov21_policy1508aware_yb_current": ("control_case1_params_oracle_tape.toml", [
        "Nov 21 separation, peg control: the 1508 fee parameters with peg-aware fees (crvUSD-rate oracle tape, as",
        "case 2) and the YieldBasis settings live since Nov 21 (pool donation 0.90%, releverage fee 1.40%).",
    ], [('id = "control-case1-params-on-crvusd-oracle-tape"', 'id = "nov21-policy1508aware-yb-current"'),
        ("donation_apy = 0.013", "donation_apy = 0.009"),
        ("yb_releverage_fee = 0.015\n", "yb_releverage_fee = 0.014\n"),
        ("yb_releverage_fee = 0.015 }", "yb_releverage_fee = 0.014 }")]),
    "case3_k0_identity": (C2, [
        "Case 3 identity check: case 2 on the case 3 evaluator (study/policies/report_lean_peg.hpp) with peg_k = 0.",
        "Must reproduce case2_repro bit for bit.",
    ], [('id = "case2-repro-team-config"', 'id = "case3-k0-identity"'), *CASE3,
        (f"policy_params = {P9}", f"policy_params = {P9[:-1]}, 0.0]")]),
}


USD_TAPE = [  # peg-unaware fees: the tape without the rate-oracle arrays (as case 1); the book is then at par too
    ('id = "ethusd-crvusd-blocks"', 'id = "ethusd-crvusd-blocks-usd-report"'),
    ('block_tape = "../../curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/'
     'eth-d22-blocks-20250324-20261109.npz"', 'block_tape = "../inputs/eth-d22-blocks-20250324-20261109-usd-report.npz"'),
]
PARALLEL = [("batch_size = 1\nworkers = 1", "batch_size = 1\nworkers = 6")]
BASES = "[0.004, 0.005, 0.006, 0.007, 0.008, 0.009]"
KS = "[-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0, 4.0]"
EDGES = "[1.0, 1.25, 1.5, 1.75, 2.0]"
P10 = f"policy_params = {P9[:-1]}, 0.0]"

GRIDS = {  # name: (base config, header, substitutions, [candidate.axes] lines)
    "g3_peg_aware_k_x_base": (C2, [
        "Case 3 main grid (Axis B): the depeg-scaled fee base_eff = base_fee + peg_k (1 - q) on case 2 (peg-aware fees,",
        "aggregator book), swept over peg_k x base_fee. peg_k = 0 is case 2's design at each base fee.",
    ], [('id = "case2-repro-team-config"', 'id = "g3-peg-aware-k-x-base"'), *CASE3,
        (f"policy_params = {P9}", P10), *PARALLEL],
        [f'"policy_params.0" = {BASES}', f'"policy_params.9" = {KS}']),
    "g3_peg_unaware_base": (C2, [
        "Case 3 Axis A arm: case 2's parameters with peg-unaware fees (USD-report tape, as case 1; peg_k has no effect",
        "without a rate oracle), swept over base_fee. Compare with g3_peg_aware_k_x_base at peg_k = 0 on yb_apy_par.",
    ], [('id = "case2-repro-team-config"', 'id = "g3-peg-unaware-base"'), *CASE3, *USD_TAPE,
        (f"policy_params = {P9}", P10), *PARALLEL],
        [f'"policy_params.0" = {BASES}']),
    "g3_driver_crvusd_base": (C2, [
        "Case 3 Axis C arm: case 2 with the peg-aware price-scale driver (driver_crvusd = 1), swept over base_fee.",
    ], [('id = "case2-repro-team-config"', 'id = "g3-driver-crvusd-base"'), *CASE3,
        ("arb_settle_offset_s = 1, driver_crvusd = 0", "arb_settle_offset_s = 1, driver_crvusd = 1"),
        (f"policy_params = {P9}", P10), *PARALLEL],
        [f'"policy_params.0" = {BASES}']),
}
# Robust versions of the three case 3 grids: each candidate also at five arbitrage entry hurdles, so every comparison
# can be made on the mean over hurdles and on how many hurdles agree (single runs swing ~2 pt on path noise alone).
for g in ("g3_peg_aware_k_x_base", "g3_peg_unaware_base", "g3_driver_crvusd_base"):
    base, header, subs, axes = GRIDS[g]
    r = "r3" + g[2:]
    GRIDS[r] = (base, header + ["Robust version: also swept over five arbitrage entry hurdles (path-noise dither)."],
                [(o, n.replace(g.replace("_", "-"), r.replace("_", "-"))) for o, n in subs],
                axes + [f'"pool.costs.entry_edge_bps" = {EDGES}'])
# Extension: the robust grid's best cells sat at its edge (peg_k = -2), so extend peg_k downwards around base 0.60%.
GRIDS["r3_peg_aware_k_ext"] = (C2, [
    "Case 3 extension: peg_k beyond the main grid's edge, around case 2's base fee, at five entry hurdles.",
], [('id = "case2-repro-team-config"', 'id = "r3-peg-aware-k-ext"'), *CASE3, (f"policy_params = {P9}", P10), *PARALLEL],
    ['"policy_params.0" = [0.0055, 0.006, 0.0065]', '"policy_params.9" = [-12.0, -8.0, -6.0, -4.0, -3.0, -2.0]',
     f'"pool.costs.entry_edge_bps" = {EDGES}'])
# Control for the extension: is peg_k < 0 just a lower average fee? Flat fees (peg_k = 0) at fine base steps covering
# the time-averaged base_eff of the best peg_k < 0 cells, at five entry hurdles.
GRIDS["r3_flat_base_fine"] = (C2, [
    "Case 3 control: flat base fee (peg_k = 0) at fine steps, at five entry hurdles. Tests whether peg_k < 0 is only",
    "a lower average fee.",
], [('id = "case2-repro-team-config"', 'id = "r3-flat-base-fine"'), *CASE3, (f"policy_params = {P9}", P10), *PARALLEL],
    ['"policy_params.0" = [0.0050, 0.0052, 0.0054, 0.0055, 0.0056, 0.0058, 0.0060, 0.0062]',
     f'"pool.costs.entry_edge_bps" = {EDGES}'])
# Matched-average control where no run gets stuck: flat fees equal to the time-averaged base_eff of peg_k = -2 at base
# 0.70 / 0.80 / 0.90% (each -0.055%, from the tape's oracle rate), at five entry hurdles.
GRIDS["r3_flat_matched"] = (C2, [
    "Case 3 control: flat base fee at the time-averaged base_eff of peg_k = -2 at base 0.70/0.80/0.90%.",
], [('id = "case2-repro-team-config"', 'id = "r3-flat-matched"'), *CASE3, (f"policy_params = {P9}", P10), *PARALLEL],
    ['"policy_params.0" = [0.00645, 0.00745, 0.00845]', f'"pool.costs.entry_edge_bps" = {EDGES}'])
# Trade-cost check: the baseline charges arbitrageurs no gas and no report cost, which favours many small trades.
# Case 2 (peg_k 0) vs the best case 3 cell (peg_k -2) at base 0.60%, with a per-trade cost of 1 or 5 crvUSD.
GRIDS["r3_trade_cost"] = (C2, [
    "Case 3 trade-cost check: peg_k 0 vs -2 at base 0.60% with gas_coin0 = 1 or 5 crvUSD per trade, five hurdles.",
], [('id = "case2-repro-team-config"', 'id = "r3-trade-cost"'), *CASE3, (f"policy_params = {P9}", P10), *PARALLEL],
    ['"policy_params.9" = [-2.0, 0.0]', '"pool.costs.gas_coin0" = [1.0, 5.0]', f'"pool.costs.entry_edge_bps" = {EDGES}'])
# Path-noise check: each Nov 21 / control corner rerun at five arbitrage entry hurdles (1.5 bp is the baseline).
for corner in ("case1_first_propamm", "control_case1_params_oracle_tape", "case2_repro",
               "nov21_policy1508_yb_current", "nov21_policy1525_yb_prop60", "nov21_policy1508aware_yb_current"):
    GRIDS[f"noise_{corner}"] = (f"{corner}.toml", [
        f"Path-noise check: {corner} at five arbitrage entry hurdles (entry_edge_bps; baseline 1.5).",
    ], [*PARALLEL], [f'"pool.costs.entry_edge_bps" = {EDGES}'])


def derive(name: str, base: str, header: list[str], subs: list[tuple[str, str]], axes: list[str] | None = None) -> None:
    src = (CFG / base).read_text()
    out = src
    for old, new in subs:
        if out.count(old) != 1:
            raise SystemExit(f"{name}: {old!r} matches {out.count(old)} times in {base}")
        out = out.replace(old, new)
    out = "".join(f"# {line}\n" for line in header) + "#\n" + out
    if axes:
        if "[candidate.axes]" in out:
            raise SystemExit(f"{name}: base config already has axes")
        out = out.rstrip("\n") + "\n\n[candidate.axes]\n" + "".join(f"{a}\n" for a in axes)
    (CFG / f"{name}.toml").write_text(out)
    diff = [d for d in difflib.unified_diff(src.splitlines(), out.splitlines(), lineterm="", n=0)
            if d[:1] in "+-" and not d.startswith(("+++", "---", "+#"))]
    print(f"== {name}.toml  (from {base})")
    for d in diff:
        print("   " + d[:180])


def main() -> None:
    for name, (base, header, subs) in SPECS.items():
        derive(name, base, header, subs)
    for name, (base, header, subs, axes) in GRIDS.items():
        derive(name, base, header, subs, axes)


if __name__ == "__main__":
    main()
