"""Count 'stuck' runs: price_scale stops following the market for months (max 7-day |price_scale/CEX - 1| far above
normal). Found while explaining the run-to-run swings: at base 0.55%, hurdle 2.0 bp, price_scale sat near $1,850 from
Apr 2025 to Jan 2026 while ETH went to $4,400 (study/runs/fork_flat055.txt). Normal runs peak at 6-10%.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/stuck_scan.py
output: study/runs/stuck_scan.txt (also printed)
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from analyze_case3 import by_hurdle, grid, paired, pct  # noqa: E402

STUCK = 0.20  # max 7-day price_scale gap above 20% = stuck (normal runs: 6-10%)


def stuck_mask(v: dict) -> np.ndarray:
    return v["max_7d_rel_price_diff"] > STUCK


def main() -> None:
    out: list[str] = []
    p = out.append
    p(f"== Runs where price_scale got stuck (max 7-day gap > {100 * STUCK:.0f}%), per grid")
    for g in ("noise_case1_first_propamm", "noise_control_case1_params_oracle_tape", "noise_case2_repro",
              "noise_nov21_policy1508_yb_current", "noise_nov21_policy1525_yb_prop60",
              "noise_nov21_policy1508aware_yb_current", "r3_peg_aware_k_x_base", "r3_peg_aware_k_ext",
              "r3_flat_base_fine", "r3_peg_unaware_base", "r3_driver_crvusd_base"):
        _, m = grid(g)
        s = stuck_mask(m)
        ok, bad = m["yb_apy"][~s], m["yb_apy"][s]
        p(f"  {g:42s} stuck {int(s.sum()):3d}/{len(s):3d}   YB APY normal runs {pct(ok.mean()) if len(ok) else '   n/a '}"
          f"  stuck runs {pct(bad.mean()) if len(bad) else '   n/a '}")
    p("")
    p("== Case 3 grid: stuck runs per cell (of 5 hurdles). Rows base_fee, columns peg_k")
    coords, _ = grid("r3_peg_aware_k_x_base")
    bases = sorted({c["policy_params.0"] for c in coords})
    ks = sorted({c["policy_params.9"] for c in coords})
    p(f"{'base':>6s} " + "".join(f"{k:>6.1f}" for k in ks))
    for b in bases:
        p(f"{100 * b:5.2f}% " + "".join(
            f"{int(stuck_mask(by_hurdle('r3_peg_aware_k_x_base', {'policy_params.0': b, 'policy_params.9': k})).sum()):6d}"
            for k in ks))
    p("")
    p("== Flat-fee control: stuck runs per base fee (of 5)")
    for b in (0.0050, 0.0052, 0.0054, 0.0055, 0.0056, 0.0058, 0.0060, 0.0062):
        v = by_hurdle("r3_flat_base_fine", {"policy_params.0": b})
        p(f"  flat {100 * b:.2f}%: stuck {int(stuck_mask(v).sum())}/5; YB normal-run mean "
          f"{pct(v['yb_apy'][~stuck_mask(v)].mean()) if (~stuck_mask(v)).any() else 'n/a'}")
    p("")
    p("== peg_k extension: stuck runs per cell (of 5)")
    coords, _ = grid("r3_peg_aware_k_ext")
    eb = sorted({c["policy_params.0"] for c in coords})
    ek = sorted({c["policy_params.9"] for c in coords})
    p(f"{'base':>6s} " + "".join(f"{k:>6.0f}" for k in ek))
    for b in eb:
        p(f"{100 * b:5.2f}% " + "".join(
            f"{int(stuck_mask(by_hurdle('r3_peg_aware_k_ext', {'policy_params.0': b, 'policy_params.9': k})).sum()):6d}"
            for k in ek))
    p("")
    p("== Key comparisons restricted to hurdles where neither run is stuck (paired)")
    for lab, (ga, fa), (gb, fb) in (
            ("case 3 (0.60%, k -2) vs case 2", ("r3_peg_aware_k_x_base", {"policy_params.0": 0.006, "policy_params.9": -2.0}),
             ("r3_peg_aware_k_x_base", {"policy_params.0": 0.006, "policy_params.9": 0.0})),
            ("case 3 (0.60%, k -2) vs flat 0.55%", ("r3_peg_aware_k_x_base", {"policy_params.0": 0.006, "policy_params.9": -2.0}),
             ("r3_flat_base_fine", {"policy_params.0": 0.0055})),
            ("case 3 (0.60%, k -3) vs flat 0.52%", ("r3_peg_aware_k_ext", {"policy_params.0": 0.006, "policy_params.9": -3.0}),
             ("r3_flat_base_fine", {"policy_params.0": 0.0052})),
            ("1525 vs 1508 fees, YB current", ("noise_case2_repro", {}), ("noise_nov21_policy1508_yb_current", {})),
            ("1525 vs 1508 fees, YB prop 60", ("noise_nov21_policy1525_yb_prop60", {}), ("noise_case1_first_propamm", {}))):
        a, b = by_hurdle(ga, fa), by_hurdle(gb, fb)
        keep = ~stuck_mask(a) & ~stuck_mask(b)
        if keep.sum() == 0:
            p(f"  {lab:38s} no hurdle with both runs normal")
            continue
        d = 100 * (a["yb_apy"][keep] - b["yb_apy"][keep])
        p(f"  {lab:38s} {d.mean():+5.2f} pt over {int(keep.sum())} hurdles (wins {int((d > 0).sum())}/{int(keep.sum())}, "
          f"range {d.min():+.2f}..{d.max():+.2f}); stuck: A {int(stuck_mask(a).sum())}/5, B {int(stuck_mask(b).sum())}/5")
    p("")
    p("== Matched-average control in the never-stuck zone: peg_k = -2 vs a flat fee at the same time-averaged fee")
    for b, f in ((0.007, 0.00645), (0.008, 0.00745), (0.009, 0.00845)):
        a = by_hurdle("r3_peg_aware_k_x_base", {"policy_params.0": b, "policy_params.9": -2.0})
        z = by_hurdle("r3_peg_aware_k_x_base", {"policy_params.0": b, "policy_params.9": 0.0})
        v = by_hurdle("r3_flat_matched", {"policy_params.0": f})
        p(f"  base {100 * b:.2f}%: k -2 {pct(a['yb_apy'].mean())} | flat {100 * f:.3f}% {pct(v['yb_apy'].mean())} | "
          f"flat {100 * b:.2f}% {pct(z['yb_apy'].mean())}  (stuck: {int(stuck_mask(a).sum())}, {int(stuck_mask(v).sum())}, "
          f"{int(stuck_mask(z).sum())} of 5)")
        p(f"     k -2 vs flat at the same average fee: {paired(a['yb_apy'], v['yb_apy'])}")
        p(f"     k -2 vs flat at the base fee:         {paired(a['yb_apy'], z['yb_apy'])}")
    p("")
    p("== Trade-cost check: base 0.60%, peg_k -2 vs 0, arbitrageur pays gas per trade (baseline: 0)")
    z0 = by_hurdle("r3_peg_aware_k_x_base", {"policy_params.0": 0.006, "policy_params.9": 0.0})
    k0 = by_hurdle("r3_peg_aware_k_x_base", {"policy_params.0": 0.006, "policy_params.9": -2.0})
    p(f"  gas 0:  k -2 {pct(k0['yb_apy'].mean())} ({k0['trades'].mean():.0f} trades)  k 0 {pct(z0['yb_apy'].mean())} "
      f"({z0['trades'].mean():.0f} trades)  diff {paired(k0['yb_apy'], z0['yb_apy'])}")
    for gas in (1.0, 5.0):
        a = by_hurdle("r3_trade_cost", {"policy_params.9": -2.0, "pool.costs.gas_coin0": gas})
        z = by_hurdle("r3_trade_cost", {"policy_params.9": 0.0, "pool.costs.gas_coin0": gas})
        p(f"  gas {gas:.0f}:  k -2 {pct(a['yb_apy'].mean())} ({a['trades'].mean():.0f} trades)  k 0 {pct(z['yb_apy'].mean())} "
          f"({z['trades'].mean():.0f} trades)  diff {paired(a['yb_apy'], z['yb_apy'])}  stuck {int(stuck_mask(a).sum())}, "
          f"{int(stuck_mask(z).sum())}")
    (ROOT / "study/runs/stuck_scan.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
