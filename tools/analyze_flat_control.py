"""Control: is peg_k < 0 only a lower average fee? Compare the best peg_k < 0 cells with flat fees (peg_k = 0) set to
the same time-averaged base_eff, paired by entry hurdle.

Time-averaged base_eff over the window (from the tape's oracle rate, hack excluded):
  base 0.60% k -2 -> 0.545%;  base 0.60% k -3 -> 0.524%;  base 0.55% k -3 -> 0.476%;  base 0.65% k -4 -> 0.557%.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/analyze_flat_control.py
output: study/runs/flat_control.txt (also printed)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from analyze_case3 import by_hurdle, paired, pct  # noqa: E402

FLAT = "r3_flat_base_fine"
BASES = (0.0050, 0.0052, 0.0054, 0.0055, 0.0056, 0.0058, 0.0060, 0.0062)


def main() -> None:
    out: list[str] = []
    p = out.append
    p("== Flat base fee (peg_k = 0), mean over 5 entry hurdles")
    for b in BASES:
        v = by_hurdle(FLAT, {"policy_params.0": b})
        p(f"  flat {100 * b:.2f}%: YB {pct(v['yb_apy'].mean())}  par {pct(v['yb_apy_par'].mean())}  "
          f"LP {pct(v['apy_net'].mean())}  per hurdle: " + " ".join(pct(x) for x in v["yb_apy"]))
    p("")
    p("== Depeg-scaled cells vs flat fees at the same (or nearby) average fee, YB APY paired by hurdle")
    cells = [("r3_peg_aware_k_x_base", 0.006, -2.0, (0.0054, 0.0055, 0.0056)),
             ("r3_peg_aware_k_ext", 0.006, -3.0, (0.0050, 0.0052, 0.0054)),
             ("r3_peg_aware_k_ext", 0.0055, -3.0, (0.0050, 0.0052)),
             ("r3_peg_aware_k_ext", 0.0065, -4.0, (0.0054, 0.0055, 0.0056))]
    for grid_name, b, k, flats in cells:
        a = by_hurdle(grid_name, {"policy_params.0": b, "policy_params.9": k})
        p(f"  base {100 * b:.2f}% peg_k {k:+.0f} (YB {pct(a['yb_apy'].mean())}):")
        for f in flats:
            v = by_hurdle(FLAT, {"policy_params.0": f})
            p(f"     vs flat {100 * f:.2f}%: {paired(a['yb_apy'], v['yb_apy'])}")
    best_flat = max(BASES, key=lambda b: by_hurdle(FLAT, {"policy_params.0": b})["yb_apy"].mean())
    bf = by_hurdle(FLAT, {"policy_params.0": best_flat})
    p("")
    p(f"== Best flat fee: {100 * best_flat:.2f}% -> YB {pct(bf['yb_apy'].mean())}")
    c2 = by_hurdle(FLAT, {"policy_params.0": 0.0060})
    p(f"   vs case 2's 0.60%: {paired(bf['yb_apy'], c2['yb_apy'])}")
    (ROOT / "study/runs/flat_control.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
