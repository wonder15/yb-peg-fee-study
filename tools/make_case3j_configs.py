"""Configs for case 3J: the joint YB-APY x TRD optimisation of the depeg-scaled fee (Wonder, 2026-12-01).

Question: is there a fee schedule that both raises YB APY and keeps the Temporary Redemption Discount (TRD) low, and
how do case 1, case 2 and that schedule compare over the study window, given the crvUSD path that actually occurred?

Pre-registered design (written before any case 3J result):
- Evaluator: study/policies/report_lean_peg2.hpp; everything else is case 2 (vote 1525 + current YB settings).
  Gas 0.3 crvUSD per arbitrage swap in every run (measured on chain, see CASE3B.md).
- TRD (docs.yieldbasis.com, "Fundamental Value, Redemption Value, and TRD"): TRD = preview_withdraw / pricePerShare - 1,
  recomputed hourly from every run's full trace by tools/trd.py (checked against the live LT: tools/onchain_trd.py).
  Per run: TRD_mean = time mean of the discount max(0, -TRD) in bp; TRD_p99 = its 99th percentile (the worst ~3.6
  days a year); also the worst hour and the hours with a discount above 1%.
- DISCOVERY grid (20 discovery hurdles 1.000 .. 1.950 bp): base {0.500, 0.525, ..., 0.650}% x peg_k {-1, -2, -3, -4,
  -6, -8} x fee_floor {none, 0.45%, 0.50%} (126 cells), plus the flat fees k = 0 (7 cells, c3b_disc_flat, same hurdles,
  same evaluator). Reference = case 2 (base 0.60%, k = 0).
- Cell value = mean over the 20 discovery hurdles. Selection rule:
    J (joint optimum)  = the cell with the highest mean YB APY among cells with TRD_mean <= reference TRD_mean AND
                         TRD_p99 <= reference TRD_p99 (no worse redemption risk than case 2).
    A (APY-only)       = the cell with the highest mean YB APY, unconstrained.
    Pareto set         = cells not dominated on (YB APY up, TRD_mean down).
- VALIDATION (20 different hurdles 1.025 .. 1.975 bp): J and A with the real depeg signal, J with its six placebo
  signals, and case 1 (vote 1508 + YB prop 60, its own evaluator and tape) at the same gas and hurdles. Case 2 is
  c3b_val_flat at base 0.60%. All with hourly TRD. Paired by hurdle; bootstrap CI; sign test (tools/case3b_stats.py).

usage: /usr/bin/python3 -B -I tools/make_case3j_configs.py [validation]   -> study/configs/c3j_*.toml
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_case3b_configs import DISCOVERY, METRICS, VALIDATION, write  # noqa: E402

CFG = Path(__file__).resolve().parents[1] / "study/configs"
BASES = "[0.005, 0.00525, 0.0055, 0.00575, 0.006, 0.00625, 0.0065]"
KS = "[-1.0, -2.0, -3.0, -4.0, -6.0, -8.0]"
FLOORS = "[0.0, 0.0045, 0.005]"
HDR = ["Case 3J joint optimisation (design pre-registered in tools/make_case3j_configs.py). Gas 0.3 crvUSD per swap."]


def case1_validation() -> Path:
    """Case 1 (vote 1508 + YB prop 60) at gas 0.3 on the 20 validation hurdles: same as case1_first_propamm.toml."""
    src = (CFG / "case1_first_propamm.toml").read_text()
    out = src
    for old, new in (('id = "case1-first-propamm-vote1508-yb60"', 'id = "c3j-val-case1"'),
                     ("batch_size = 1\nworkers = 1", "batch_size = 1\nworkers = 8"),
                     ("gas_coin0 = 0.0", "gas_coin0 = 0.3")):
        if out.count(old) != 1:
            raise SystemExit(f"case1: {old!r} matches {out.count(old)} times")
        out = out.replace(old, new)
    lines = out.splitlines()
    k = next(i for i, ln in enumerate(lines) if ln.startswith("metric_fields = "))
    lines[k] = f"metric_fields = [{METRICS}]"
    out = "# " + HDR[0] + "\n# Case 1 on the 20 validation hurdles.\n#\n" + "\n".join(lines).rstrip("\n")
    out += f'\n\n[candidate.axes]\n"pool.costs.entry_edge_bps" = {VALIDATION}\n'
    path = CFG / "c3j_val_case1.toml"
    path.write_text(out)
    print(f"== {path.name}")
    return path


def validation(cells: dict[str, list[float]]) -> None:
    """Validation configs for the selected cells: {name: [base, k, floor]}; the first is J (gets the placebos)."""
    for i, (name, (base, k, floor)) in enumerate(cells.items()):
        sig = "[0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]" if i == 0 else "[0.0]"
        p15 = f"[{base}, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, {k}, 0.0, 0.0, 0.0, {floor}, 0.0]"
        write(f"c3j_val_{name}", HDR + [f"VALIDATION of cell {name}: base {100 * base:.3f}% k {k:+.0f} floor "
                                        f"{100 * floor:.2f}% (signal 0 = real depeg, 2..7 = placebos)."],
              [f'"policy_params.14" = {sig}', f'"pool.costs.entry_edge_bps" = {VALIDATION}'],
              [("policy_params = [0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, "
                "0.0, 0.0, 0.0]", f"policy_params = {p15}")])


def main() -> None:
    write("c3j_disc_sched", HDR + ["DISCOVERY: base x peg_k x fee_floor, 20 discovery hurdles (flat k = 0 cells: "
                                   "c3b_disc_flat)."],
          [f'"policy_params.0" = {BASES}', f'"policy_params.9" = {KS}', f'"policy_params.13" = {FLOORS}',
           f'"pool.costs.entry_edge_bps" = {DISCOVERY}'])
    case1_validation()


if __name__ == "__main__":
    main()
