"""Case 3b, step 3: the validation results (20 hurdles not used for selection), placebos and the decomposition.

For each selected cell: YB APY vs the reference, vs the flat fee with the same time-averaged fee, and vs each placebo
signal (same values, so the same average cut, at other times), all paired by hurdle with bootstrap CIs. Then where the
gain comes from: fee income (fee_coin0_apy), rebalancing cost (net_step_cost_apy), arbitrage take (arb_take_apy), and
the 'stuck' share, cell vs reference.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3b_validate.py
output: study/runs/c3b_validation.txt (also printed)
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells, fmt, paired, stuck, summary  # noqa: E402

TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
EXCLUDED = (1793304000, 1793347200)
PLACEBO = {2.0: "shift +91 d", 3.0: "shift +182 d", 4.0: "shift +273 d", 5.0: "reversed",
           6.0: "timed to ETH vol", 7.0: "timed against ETH vol"}
DECOMP = (("fee_coin0_apy", "fee income"), ("net_step_cost_apy", "rebalancing cost"), ("arb_take_apy", "arb take"),
          ("trades", "trades"), ("avg_rel_price_diff", "mean tracking gap"))


def avg_base_eff(v: list[float]) -> float:
    """Time-averaged base_eff of a parameter vector over the window (real depeg from the tape's oracle_live)."""
    with np.load(TAPE) as z:
        q = z["oracle_live"].astype(float)
        t0 = float(np.asarray(z["t0"]).ravel()[0])
    t = t0 + 12 * np.arange(len(q))
    keep = ~((t >= EXCLUDED[0]) & (t < EXCLUDED[1]))
    d = np.clip(1 - q[keep], -0.05, 0.05)
    base, k, knee, k2, deep, floor = v[0], v[9], v[10] / 1e4, v[11], v[12], v[13]
    raw = base + k * d
    if knee > 0:
        beyond = d >= knee
        raw = np.where(beyond, deep if deep > 0 else base + k * knee + k2 * (d - knee), raw)
    return float(np.clip(raw, max(1e-5, floor), v[2]).mean())


def cell_params(name: str) -> list[float]:
    text = (ROOT / "study/configs" / f"{name}.toml").read_text()
    line = next(ln for ln in text.splitlines() if ln.startswith("policy_params = "))
    return [float(x) for x in line.split("=", 1)[1].strip(" []").split(",")]


def main() -> None:
    out: list[str] = []
    p = out.append
    flat = cells("c3b_val_flat")
    ref = flat[(("policy_params.0", 0.006),)]
    p("== Case 3b VALIDATION: 20 hurdles never used for selection, gas 0.3 crvUSD/swap. Paired by hurdle.")
    p(f"reference (base 0.60%, no depeg term): {summary(ref)}")
    p("-- flat base fee")
    for k, c in sorted(flat.items()):
        p(f"   flat {100 * dict(k)['policy_params.0']:.3f}%: {summary(c)}  vs ref {fmt(paired(c, ref))}")
    drv = next(iter(cells("c3b_val_drv").values()))
    p(f"-- peg-aware price driver: {summary(drv)}  vs ref {fmt(paired(drv, ref))}")
    p("")
    flat_bases = sorted(dict(k)["policy_params.0"] for k in flat)
    for i in range(1, 6):
        name = f"c3b_val_top{i}"
        if not (ROOT / "study/runs" / name / "run.json").exists():
            continue
        v = cell_params(name)
        g = cells(name)
        real = g[(("policy_params.14", 0.0),)]
        ab = avg_base_eff(v)
        near = min(flat_bases, key=lambda b: abs(b - ab))
        fm = flat[(("policy_params.0", near),)]
        p(f"== Selected cell {i}: base {100 * v[0]:.3f}% k {v[9]:+.0f} knee {v[10]:.0f}bp k2 {v[11]:+.0f} "
          f"floor {100 * v[13]:.2f}%  (time-averaged fee {100 * ab:.3f}%)")
        p(f"   real depeg signal:     {summary(real)}")
        p(f"   vs reference:          {fmt(paired(real, ref))}")
        p(f"   vs flat {100 * near:.3f}% (same avg fee): {fmt(paired(real, fm))}")
        for s, lab in PLACEBO.items():
            pl = g[(("policy_params.14", s),)]
            p(f"   vs placebo {lab:22s} {fmt(paired(real, pl))}   (placebo itself {summary(pl)})")
        pls = np.vstack([g[(("policy_params.14", s),)]["yb_apy"] for s in PLACEBO])
        d = 100 * (real["yb_apy"] - pls.mean(axis=0))
        p(f"   vs mean of all 6 placebos: {d.mean():+5.2f} pt, wins {int((d > 0).sum())}/{len(d)}")
        p("   where it comes from (cell - reference, mean over hurdles; APY terms in pt/yr):")
        for key, lab in DECOMP:
            a, b = real[key], ref[key]
            scale = 1 if key == "trades" else 100
            p(f"     {lab:18s} {scale * a.mean():10.3f} vs {scale * b.mean():10.3f}  diff {scale * (a - b).mean():+8.3f}")
        p(f"     stuck runs: cell {int(stuck(real).sum())}/20, reference {int(stuck(ref).sum())}/20")
        both = ~stuck(real) & ~stuck(ref)
        if both.sum() >= 5:
            dd = 100 * (real["yb_apy"][both] - ref["yb_apy"][both])
            p(f"     vs reference on the {int(both.sum())} hurdles where neither is stuck: {dd.mean():+.2f} pt, "
              f"wins {int((dd > 0).sum())}/{int(both.sum())}")
        p("")
    (ROOT / "study/runs/c3b_validation.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
