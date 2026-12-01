"""Case 3b, step 2: rank the discovery cells and write the validation configs (pre-registered rule).

Rule (fixed before looking): rank every depeg cell (lin + knee grids) by discovery mean YB APY over its 20 hurdles;
take the top 5. Validation = 20 new hurdles for: the reference (base 0.60%, no depeg term), the flat-fee grid, the
driver arm, the 5 selected cells with the real depeg signal, and the same 5 cells with each of the six placebo
signals (signal_id 2..7). Writes study/runs/c3b_selection.txt and study/configs/c3b_val_*.toml.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_select.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells, fmt, paired, stuck, summary  # noqa: E402
from make_case3b_configs import VALIDATION, write  # noqa: E402

P = {"policy_params.0": 0, "policy_params.9": 9, "policy_params.10": 10, "policy_params.11": 11,
     "policy_params.13": 13, "policy_params.14": 14}
DEFAULT = [0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
P15 = "[0.006, 0.80, 0.02, 90.0, 5400.0, 10800.0, 0.0075, 0.005, 5400.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]"


def label(key: tuple) -> str:
    d = dict(key)
    s = f"base {100 * d.get('policy_params.0', 0.006):.3f}%"
    if "policy_params.9" in d:
        s += f" k {d['policy_params.9']:+.0f}"
    if d.get("policy_params.10"):
        s += f" knee {d['policy_params.10']:.0f}bp k2 {d.get('policy_params.11', 0):+.0f}"
    if d.get("policy_params.13"):
        s += f" floor {100 * d['policy_params.13']:.2f}%"
    return s


def params(key: tuple) -> list[float]:
    v = list(DEFAULT)
    for k, x in key:
        v[P[k]] = float(x)
    return v


def main() -> None:
    out: list[str] = []
    p = out.append
    flat = cells("c3b_disc_flat")
    ref_key = (("policy_params.0", 0.006),)
    ref = flat[ref_key]
    p("== Case 3b discovery (20 hurdles, gas 0.3 crvUSD/swap). Reference: base 0.60%, no depeg term")
    p(f"   reference YB APY {summary(ref)}")
    p("-- flat base fee")
    for k, c in sorted(flat.items()):
        p(f"   {label(k):40s} {summary(c)}  vs ref {fmt(paired(c, ref))}")
    drv = next(iter(cells("c3b_disc_drv").values()))
    p(f"-- peg-aware price driver: {summary(drv)}  vs ref {fmt(paired(drv, ref))}")
    allc = {("lin",) + k: c for k, c in cells("c3b_disc_lin").items()} | \
           {("knee",) + k: c for k, c in cells("c3b_disc_knee").items()}
    ranked = sorted(allc.items(), key=lambda kc: -kc[1]["yb_apy"].mean())
    p(f"-- all {len(ranked)} depeg cells ranked by discovery mean YB APY")
    for k, c in ranked:
        p(f"   {k[0]:4s} {label(k[1:]):48s} {summary(c)}  vs ref {fmt(paired(c, ref))}")
    # Deviation from the pre-registered rule, decided before any validation run: cells whose 20 discovery runs are
    # bit-identical are the same policy in practice (e.g. a knee beyond the depeg at which the fee already sits at its
    # floor), so they count once; the next distinct cell takes the slot.
    top, seen = [], []
    for k, c in ranked:
        if any(np.array_equal(c["yb_apy"], s) for s in seen):
            p(f"   (duplicate of a higher-ranked cell, skipped: {k[0]} {label(k[1:])})") if len(top) < 5 else None
            continue
        seen.append(c["yb_apy"])
        top.append((k, c))
        if len(top) == 5:
            break
    p("")
    p("== Selected for validation (top 5 distinct cells by discovery mean):")
    for k, _c in top:
        p(f"   {k[0]:4s} {label(k[1:])}  params {params(k[1:])}")
    (ROOT / "study/runs/c3b_selection.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    hdr = ["Case 3b VALIDATION (20 new hurdles, gas 0.3). Written by tools/case3b_select.py from the discovery ranking."]
    hv = f'"pool.costs.entry_edge_bps" = {VALIDATION}'
    write("c3b_val_flat", hdr, ['"policy_params.0" = [0.005, 0.00525, 0.0055, 0.00575, 0.006, 0.00625, 0.0065]', hv],
          quiet=True)
    write("c3b_val_drv", hdr, [hv], [("arb_settle_offset_s = 1, driver_crvusd = 0",
                                      "arb_settle_offset_s = 1, driver_crvusd = 1")], quiet=True)
    for i, (k, _c) in enumerate(top, 1):
        v = params(k[1:])
        pp = "[" + ", ".join(repr(x) for x in v) + "]"
        write(f"c3b_val_top{i}", hdr + [f"Selected cell {i}: {k[0]} {label(k[1:])}; signal_id 0 = real depeg, "
                                        f"2..7 = placebos (study/policies/signals/README.txt)."],
              ['"policy_params.14" = [0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]', hv],
              [(f"policy_params = {P15}", f"policy_params = {pp}")], quiet=True)
    _ = stuck


if __name__ == "__main__":
    main()
