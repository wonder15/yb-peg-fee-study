"""Do refuel donations eventually unstick the pool, and how fast? (Wonder, 2026-12-01: "on a stuck position, the
donation shares gradually feed virtual price, which should allow for rebalances eventually".)

Mechanism (Twocrypto.vy tweak_price, mirrored in twocrypto.hpp 1300-1458; checked line by line): unlocked donation
shares are excluded from the supply in vp_boosted (gate 1: vp_boosted > lp_xcp_profit), and up to all of them are
BURNED to pay for a step (gate 2: after the burn, new vp >= lp_xcp_profit). Donations unlock linearly over
donation_duration = 7 days. LT donates the accrued borrower interest whenever the LEVAMM trades (yb_2l.hpp,
donate_interest; LT._distribute_borrower_fees on chain). So the budget that donations add per day is
    (refuel APY / 365) of TVL  ->  bp of virtual price per day,
and a stuck pool resumes once the unlocked donations cover one step's cost minus the profit buffer.

Per stuck episode (gap |price_scale / CEX - 1| > 5% for >= 3 days) in the given traces: duration, step cost (median
bp of vp), the unlocked donation reached (bp of supply), the moves during the episode, and the number of donation
burns (donation_shares stepping down) inside it. Also the theoretical days to fund one median step from donations
alone, at the run's refuel rate (0.9%/yr for case 2 settings).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/donation_unstick.py TRACE_DIR [...]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stuck_gate_check import newton_d  # noqa: E402

KEYS = ("t", "xp_0", "xp_1", "D", "price_scale", "price_oracle", "total_supply", "lp_xcp_profit", "vp", "vp_boosted",
        "donation_unlocked", "donation_shares", "p_cex")
STEP_MAX = 0.005
REFUEL_APY = 0.009


def load(d: Path) -> dict[str, np.ndarray]:
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    return {k: np.array([float(r[k]) for r in rows]) for k in KEYS}


def step_cost_bp(s: dict[str, np.ndarray]) -> np.ndarray:
    ps, po = s["price_scale"], s["price_oracle"]
    step = np.minimum(np.abs(po / ps - 1) / 5, STEP_MAX)
    p_new = np.where(po > ps, ps * (1 + step), ps * (1 - step))
    d_new = newton_d(s["xp_0"], s["xp_1"] * p_new / ps, s["D"])
    vp_new = d_new / 2 / np.sqrt(p_new) / s["total_supply"]
    return 1e4 * (1 - vp_new / s["vp"])


def episodes(gap: np.ndarray, t: np.ndarray, thr: float = 0.05, min_days: float = 3) -> list[tuple[int, int]]:
    on = np.abs(gap) > thr
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j + 1 < len(on) and on[j + 1]:
                j += 1
            if (t[j] - t[i]) / 86400 >= min_days:
                out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def main() -> None:
    per_day_bp = 1e4 * REFUEL_APY / 365
    print(f"refuel at {100 * REFUEL_APY:.1f}%/yr of TVL adds {per_day_bp:.3f} bp of vp per day once unlocked "
          f"(7-day linear unlock)")
    for d in map(Path, sys.argv[1:]):
        s = load(d)
        gap = s["price_scale"] / s["p_cex"] - 1
        cost = step_cost_bp(s)
        buf = 1e4 * (s["vp"] / s["lp_xcp_profit"] - 1)
        unl = 1e4 * s["donation_unlocked"] / s["total_supply"]
        burns = np.r_[False, np.diff(s["donation_shares"]) < 0]
        moves = np.r_[False, np.diff(s["price_scale"]) != 0]
        print(f"== {d}")
        print(f"{'start':10s} {'days':>5s} {'max gap':>8s} {'step cost':>9s} {'buffer':>7s} {'unlocked max':>12s} "
              f"{'moves':>6s} {'burns':>6s} {'days of refuel per step':>24s} {'ended by':>16s}")
        for i, j in episodes(gap, s["t"]):
            k = slice(i, j + 1)
            c = float(np.median(cost[k]))
            need = max(0.0, c - float(np.median(buf[k])))
            end_gap = gap[min(j + 1, len(gap) - 1)]
            ps_moved = s["price_scale"][j] / s["price_scale"][i] - 1
            cex_moved = s["p_cex"][j] / s["p_cex"][i] - 1
            how = "price_scale" if abs(ps_moved) > abs(cex_moved) else "market return"
            print(f"{str(s['t'][i].astype('datetime64[s]'))[:10]:10s} {(s['t'][j] - s['t'][i]) / 86400:5.0f} "
                  f"{100 * gap[k][np.argmax(np.abs(gap[k]))]:+7.1f}% {c:7.1f}bp {np.median(buf[k]):5.1f}bp "
                  f"{unl[k].max():10.2f}bp {int(moves[k].sum()):6d} {int(burns[k].sum()):6d} "
                  f"{need / per_day_bp:20.1f} d   {how:>16s} (end gap {100 * end_gap:+.1f}%)")
        print()


if __name__ == "__main__":
    main()
