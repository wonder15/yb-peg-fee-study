"""Is a 'stuck' run the pool's own LP-protection gate at work? Recompute, at every trace sample, the rebalance the
pool would attempt and whether it passes the gate.

tweak_price (twocrypto.hpp, a line-by-line mirror of Twocrypto.vy on twocrypto-ng 'invariant-change') moves
price_scale only if (1) vp_boosted > lp_xcp_profit and then (2) the stepped state keeps
new_virtual_price > 1 and >= lp_xcp_profit, after burning unlocked donation shares to reach max(lp_xcp_profit, vp).
The step is min(|target / price_scale - 1| / 5, adjustment_step_max = 0.5%) toward the target; here the target is
taken as price_oracle (the policy's target is clamped to price_oracle +- 20%, and in a stuck run both point the same
way). Stableswap invariant, A = 5 (pool.A 50000 / A_MULTIPLIER 10000), xcp = D / 2 / sqrt(price_scale).

Prints by month: share of samples where gate (2) fails, the median cost of one step in bp of virtual price, and the
median buffer above lp_xcp_profit. A step cost above the buffer means the pool cannot afford to move.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/stuck_gate_check.py TRACE_DIR [TRACE_DIR ...]
"""
import json
import sys
from pathlib import Path

import numpy as np

AMP, AM, N = 50000.0, 10000.0, 2.0
STEP_MAX = 0.005
KEYS = ("t", "xp_0", "xp_1", "D", "price_scale", "price_oracle", "total_supply", "lp_xcp_profit", "vp", "vp_boosted",
        "donation_unlocked", "p_cex")


def newton_d(x0: np.ndarray, x1: np.ndarray, d0: np.ndarray) -> np.ndarray:
    ann = AMP * N
    s = x0 + x1
    d = d0.copy()
    for _ in range(64):
        dp = d * d / (x0 * N) * d / (x1 * N)
        d_new = (ann * s / AM + dp * N) * d / ((ann - AM) * d / AM + (N + 1) * dp)
        if np.all(np.abs(d_new - d) <= 1e-12 * d):
            return d_new
        d = d_new
    return d


def load(d: Path) -> dict[str, np.ndarray]:
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    return {k: np.array([float(r[k]) if r.get(k) is not None else np.nan for r in rows]) for k in KEYS}


def check(trace: Path) -> None:
    s = load(trace)
    ps, po = s["price_scale"], s["price_oracle"]
    # sanity: the trace's D solves the invariant at its xp
    d_chk = newton_d(s["xp_0"], s["xp_1"], s["D"])
    err = np.nanmax(np.abs(d_chk / s["D"] - 1))
    norm = np.abs(po / ps - 1)
    step = np.minimum(norm / 5, STEP_MAX)
    p_new = np.where(po > ps, ps * (1 + step), ps * (1 - step))
    x1n = s["xp_1"] * p_new / ps
    d_new = newton_d(s["xp_0"], x1n, s["D"])
    xcp_new = d_new / N / np.sqrt(p_new)
    vp_new = xcp_new / s["total_supply"]
    goal = np.maximum(s["lp_xcp_profit"], s["vp"])
    need = np.where(vp_new < goal, s["total_supply"] - xcp_new / goal, 0.0)
    burn = np.minimum(np.maximum(need, 0), s["donation_unlocked"])
    vp_burn = xcp_new / (s["total_supply"] - burn)
    gate1 = s["vp_boosted"] > s["lp_xcp_profit"]
    gate2 = (vp_burn > 1.0) & (vp_burn >= s["lp_xcp_profit"])
    cost = 1e4 * (1 - vp_new / s["vp"])
    buf = 1e4 * (s["vp"] / s["lp_xcp_profit"] - 1)
    imb = s["xp_1"] / (s["xp_0"] + s["xp_1"])
    months = s["t"].astype("datetime64[s]").astype("datetime64[M]")
    print(f"== {trace}   (invariant check: max |D_recomputed / D - 1| = {err:.1e})")
    print(f"{'month':8s} {'gap':>7s} {'ETH share':>9s} {'step':>6s} {'step cost':>9s} {'buffer':>7s} "
          f"{'gate1 open':>10s} {'gate2 fails':>11s}")
    for m in np.unique(months):
        k = months == m
        last = np.flatnonzero(k)[-1]
        att = k & gate1 & (step > 1e-10)
        print(f"{str(m):8s} {100 * (ps[last] / s['p_cex'][last] - 1):+6.1f}% {100 * np.median(imb[k]):8.1f}% "
              f"{100 * np.median(step[k]):5.2f}% {np.median(cost[k]):7.1f}bp {np.median(buf[k]):5.1f}bp "
              f"{100 * gate1[k].mean():9.0f}% {100 * (~gate2[att]).mean() if att.any() else float('nan'):10.0f}%")
    print()


if __name__ == "__main__":
    for t in sys.argv[1:]:
        check(Path(t))
