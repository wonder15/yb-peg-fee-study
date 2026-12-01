"""Tabulate phase 1 (Nov 21 separation, driver) and the case 3 grids, with the path-noise check.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/analyze_case3.py
output: study/runs/case3.txt (also printed)
"""
from pathlib import Path

import numpy as np
from fxopt.results import read_result_columns

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "study/runs"
KEYS = ("yb_apy", "yb_apy_par", "apy_net", "yb_apy_gm60_worst", "trades", "yb_releverage_trades",
        "max_7d_rel_price_diff", "arb_pnl_coin0", "lp_fee_coin0")
CORNERS = ("case1_first_propamm", "control_case1_params_oracle_tape", "case2_repro", "nov21_policy1508_yb_current",
           "nov21_policy1525_yb_prop60", "nov21_policy1508aware_yb_current")


def grid(name: str):
    """(axis values per candidate, metric arrays) of one run; ordinals follow fxopt's CartesianGrid (sorted axes)."""
    r = read_result_columns(RUNS / name, metrics=KEYS)
    if int(r.ok_mask.sum()) != r.row_count:
        raise SystemExit(f"{name}: {r.row_count - int(r.ok_mask.sum())} failed candidates")
    axes = {k: list(v) for k, v in r.grid.axes.items()}
    names = sorted(axes)
    coords = []
    for i in range(r.row_count):
        rem, c = i, []
        for k in reversed(names):
            rem, j = divmod(rem, len(axes[k]))
            c.append(axes[k][j])
        coords.append(dict(zip(names, reversed(c))))
    return coords, {k: np.asarray(r.metrics[k], float) for k in KEYS}


def one(name: str) -> dict[str, float]:
    _, m = grid(name)
    return {k: float(v[0]) for k, v in m.items()}


def pct(x: float) -> str:
    return f"{100 * x:6.2f}%"


def section_noise(p) -> dict:
    p("== Path noise: each corner at five arbitrage entry hurdles (1.0 .. 2.0 bp; baseline 1.5 bp)")
    p(f"{'corner':40s} {'YB APY min..max':>18s} {'spread':>7s} {'YB par min..max':>18s} {'spread':>7s}")
    noise = {}
    for c in CORNERS:
        _, m = grid(f"noise_{c}")
        noise[c] = m
        p(f"{c:40s} {pct(m['yb_apy'].min())}..{pct(m['yb_apy'].max())} {100 * np.ptp(m['yb_apy']):6.2f}pt "
          f"{pct(m['yb_apy_par'].min())}..{pct(m['yb_apy_par'].max())} {100 * np.ptp(m['yb_apy_par']):6.2f}pt")
    p("")
    return noise


def section_nov21(p, noise: dict) -> None:
    p("== Nov 21 separation: fee policy x YieldBasis settings (baseline hurdle; mean over the 5 hurdles in brackets)")
    rows = [("1508 fees (peg-unaware)", "case1_first_propamm", "nov21_policy1508_yb_current"),
            ("1508 params, peg-aware fees", "control_case1_params_oracle_tape", "nov21_policy1508aware_yb_current"),
            ("1525 fees (peg-aware)", "nov21_policy1525_yb_prop60", "case2_repro")]
    p(f"{'':30s} | {'YB prop 60 (don 1.30%, relev 1.50%)':>40s} | {'YB current (don 0.90%, relev 1.40%)':>40s}")
    for label, a, b in rows:
        ma, mb = one(a), one(b)
        p(f"{label:30s} | YB {pct(ma['yb_apy'])} [{pct(noise[a]['yb_apy'].mean())}] par {pct(ma['yb_apy_par'])} | "
          f"YB {pct(mb['yb_apy'])} [{pct(noise[b]['yb_apy'].mean())}] par {pct(mb['yb_apy_par'])}")
    p("")
    for label, a, b in rows:
        ma, mb = one(a), one(b)
        p(f"{label:30s} worst-60d {pct(ma['yb_apy_gm60_worst'])} -> {pct(mb['yb_apy_gm60_worst'])}  "
          f"max 7d gap {pct(ma['max_7d_rel_price_diff'])} -> {pct(mb['max_7d_rel_price_diff'])}  "
          f"trades {ma['trades']:.0f} -> {mb['trades']:.0f}")
    p("")


def section_driver(p) -> None:
    c2, dr = one("case2_repro"), one("p1_case2_driver_crvusd")
    p("== Peg-aware price-scale driver (driver_crvusd = 1) on case 2")
    for k in ("yb_apy", "yb_apy_par", "apy_net", "yb_apy_gm60_worst", "max_7d_rel_price_diff"):
        p(f"  {k:24s} case 2 {pct(c2[k])}  driver peg-aware {pct(dr[k])}  diff {100 * (dr[k] - c2[k]):+.2f} pt")
    same = all(one("case3_k0_identity")[k] == c2[k] for k in KEYS)
    p(f"  identity check: case 3 evaluator at peg_k = 0 reproduces case 2 bit for bit: {same}")
    p("")


def section_grid(p, noise: dict):
    coords, m = grid("g3_peg_aware_k_x_base")
    bases = sorted({c["policy_params.0"] for c in coords})
    ks = sorted({c["policy_params.9"] for c in coords})
    idx = {(c["policy_params.0"], c["policy_params.9"]): i for i, c in enumerate(coords)}
    for key, title in (("yb_apy", "YB APY (book at the aggregator)"), ("yb_apy_par", "YB APY at crvUSD par"),
                       ("apy_net", "LP net APY"), ("trades", "arbitrage trades")):
        p(f"== Case 3 grid, peg-aware fees: {title}. Rows base_fee, columns peg_k (fee move per unit depeg)")
        p(f"{'base':>6s} " + "".join(f"{k:>9.1f}" for k in ks))
        for b in bases:
            vals = [m[key][idx[(b, k)]] for k in ks]
            p(f"{100 * b:5.2f}% " + "".join(f"{100 * v:8.2f}%" if key != "trades" else f"{v:9.0f}" for v in vals))
        p("")
    spread = 100 * np.ptp(noise["case2_repro"]["yb_apy"])
    p(f"== Best peg_k per base fee vs peg_k = 0 (case 2's 5-hurdle YB APY spread, for scale: {spread:.2f} pt)")
    for b in bases:
        y0, yp0 = m["yb_apy"][idx[(b, 0.0)]], m["yb_apy_par"][idx[(b, 0.0)]]
        kb = max(ks, key=lambda k: m["yb_apy"][idx[(b, k)]])
        kp = max(ks, key=lambda k: m["yb_apy_par"][idx[(b, k)]])
        p(f"  base {100 * b:4.2f}%: k=0 {pct(y0)} / par {pct(yp0)}; best k {kb:+.1f} -> "
          f"{100 * (m['yb_apy'][idx[(b, kb)]] - y0):+.2f} pt; best-par k {kp:+.1f} -> "
          f"{100 * (m['yb_apy_par'][idx[(b, kp)]] - yp0):+.2f} pt")
    p("")
    return bases, idx, m


def section_arms(p, bases, idx, m) -> None:
    ca, ma = grid("g3_peg_unaware_base")
    cc, mc = grid("g3_driver_crvusd_base")
    p("== Base-fee sweeps of three arms (case 2's other parameters): YB APY / at par")
    p(f"{'base':>6s} | {'peg-aware fees (k=0)':>24s} | {'peg-unaware fees':>24s} | {'peg-aware fees + driver':>24s}")
    for b in bases:
        i = idx[(b, 0.0)]
        ja = next(j for j, c in enumerate(ca) if c["policy_params.0"] == b)
        jc = next(j for j, c in enumerate(cc) if c["policy_params.0"] == b)
        p(f"{100 * b:5.2f}% | {pct(m['yb_apy'][i])} / {pct(m['yb_apy_par'][i])} | "
          f"{pct(ma['yb_apy'][ja])} / {pct(ma['yb_apy_par'][ja])} | {pct(mc['yb_apy'][jc])} / {pct(mc['yb_apy_par'][jc])}")
    k0 = [idx[(b, 0.0)] for b in bases]
    for key in ("yb_apy_par", "yb_apy"):
        p(f"  best / mean over base fees, {key:10s}: peg-aware {100 * m[key][k0].max():.2f} / {100 * m[key][k0].mean():.2f}"
          f"  peg-unaware {100 * ma[key].max():.2f} / {100 * ma[key].mean():.2f}"
          f"  +driver {100 * mc[key].max():.2f} / {100 * mc[key].mean():.2f}")


def by_hurdle(name: str, fixed: dict) -> dict[str, np.ndarray]:
    """Metric arrays over the five entry hurdles (sorted) for the candidates matching `fixed`."""
    coords, m = grid(name)
    rows = sorted((c["pool.costs.entry_edge_bps"], i) for i, c in enumerate(coords)
                  if all(c[k] == v for k, v in fixed.items()))
    sel = [i for _, i in rows]
    return {k: v[sel] for k, v in m.items()}


def paired(a: np.ndarray, b: np.ndarray) -> str:
    d = 100 * (a - b)
    return f"{d.mean():+5.2f} pt (wins {int((d > 0).sum())}/5, range {d.min():+.2f}..{d.max():+.2f})"


def section_robust(p) -> None:
    p("== ROBUST (5 entry hurdles per candidate, paired by hurdle). Mean over hurdles; wins = hurdles where A > B")
    p("-- Nov 21 separation, YB APY (mean over hurdles)")
    for label, a, b in (("1508 fees, peg-unaware", "case1_first_propamm", "nov21_policy1508_yb_current"),
                        ("1508 params, peg-aware", "control_case1_params_oracle_tape", "nov21_policy1508aware_yb_current"),
                        ("1525 fees, peg-aware", "nov21_policy1525_yb_prop60", "case2_repro")):
        ma, mb = by_hurdle(f"noise_{a}", {}), by_hurdle(f"noise_{b}", {})
        p(f"  {label:24s} YB prop 60 {pct(ma['yb_apy'].mean())} -> YB current {pct(mb['yb_apy'].mean())}: "
          f"current - prop60 {paired(mb['yb_apy'], ma['yb_apy'])}; LP net {paired(mb['apy_net'], ma['apy_net'])}")
    for label, a, b in (("YB prop 60", "nov21_policy1525_yb_prop60", "case1_first_propamm"),
                        ("YB current", "case2_repro", "nov21_policy1508_yb_current")):
        ma, mb = by_hurdle(f"noise_{a}", {}), by_hurdle(f"noise_{b}", {})
        p(f"  policy 1525 - 1508 at {label:10s}: YB {paired(ma['yb_apy'], mb['yb_apy'])}; "
          f"at par {paired(ma['yb_apy_par'], mb['yb_apy_par'])}")
    p("")
    g = "r3_peg_aware_k_x_base"
    coords, _ = grid(g)
    bases = sorted({c["policy_params.0"] for c in coords})
    ks = sorted({c["policy_params.9"] for c in coords})
    for key, title in (("yb_apy", "YB APY"), ("yb_apy_par", "YB APY at par"), ("apy_net", "LP net APY")):
        p(f"-- Case 3 grid, mean {title} over 5 hurdles. Rows base_fee, columns peg_k")
        p(f"{'base':>6s} " + "".join(f"{k:>9.1f}" for k in ks))
        for b in bases:
            p(f"{100 * b:5.2f}% " + "".join(
                f"{100 * by_hurdle(g, {'policy_params.0': b, 'policy_params.9': k})[key].mean():8.2f}%" for k in ks))
        p("")
    p("-- Case 3: each peg_k vs peg_k = 0 at the same base fee, YB APY paired by hurdle")
    for b in bases:
        z = by_hurdle(g, {"policy_params.0": b, "policy_params.9": 0.0})
        p(f"  base {100 * b:4.2f}%:")
        for k in ks:
            if k != 0.0:
                a = by_hurdle(g, {"policy_params.0": b, "policy_params.9": k})
                p(f"     k {k:+4.1f}: YB {paired(a['yb_apy'], z['yb_apy'])}  par {paired(a['yb_apy_par'], z['yb_apy_par'])}")
    p("")
    p("-- Arms at each base fee (peg_k = 0), paired by hurdle: A = peg-aware fees (case 2 design)")
    for b in bases:
        aw = by_hurdle(g, {"policy_params.0": b, "policy_params.9": 0.0})
        un = by_hurdle("r3_peg_unaware_base", {"policy_params.0": b})
        dr = by_hurdle("r3_driver_crvusd_base", {"policy_params.0": b})
        p(f"  base {100 * b:4.2f}%: aware {pct(aw['yb_apy'].mean())} / par {pct(aw['yb_apy_par'].mean())}; "
          f"unaware {pct(un['yb_apy'].mean())}; +driver {pct(dr['yb_apy'].mean())}")
        p(f"     aware - unaware, at par: {paired(aw['yb_apy_par'], un['yb_apy_par'])};  "
          f"at market: {paired(aw['yb_apy'], un['yb_apy'])}")
        p(f"     driver peg-aware - aware: YB {paired(dr['yb_apy'], aw['yb_apy'])}")
    p("")
    best = max(((b, k) for b in bases for k in ks),
               key=lambda bk: by_hurdle(g, {"policy_params.0": bk[0], "policy_params.9": bk[1]})["yb_apy"].mean())
    c2 = by_hurdle(g, {"policy_params.0": 0.006, "policy_params.9": 0.0})
    bb = by_hurdle(g, {"policy_params.0": best[0], "policy_params.9": best[1]})
    p(f"-- Best cell by mean YB APY: base {100 * best[0]:.2f}%, peg_k {best[1]:+.1f}: {pct(bb['yb_apy'].mean())} "
      f"vs case 2 (0.60%, 0) {pct(c2['yb_apy'].mean())}: {paired(bb['yb_apy'], c2['yb_apy'])}")


def main() -> None:
    out: list[str] = []
    p = out.append
    noise = section_noise(p)
    section_nov21(p, noise)
    section_driver(p)
    bases, idx, m = section_grid(p, noise)
    section_arms(p, bases, idx, m)
    p("")
    section_robust(p)
    (RUNS / "case3.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()

