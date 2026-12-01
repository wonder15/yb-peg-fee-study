"""Do refuel donations unstick a stuck pool in the model? Per month of a trace: how many donations landed
(donation_shares stepping up), how many shares were burned to pay a rebalance (stepping down without a supply rise),
mean donated / unlocked shares as bp of supply, the vp buffer above lp_xcp_profit, and how often price_scale moved.

Donation timing in the harness: the LT borrower-interest donation runs inside the YB actor's fill (yb_2l.hpp,
try_fire -> donate_interest), i.e. only when an arbitrageur trades against the LEVAMM. Interest keeps accruing in
between and is donated in one lump at the next fill.

usage: /usr/bin/python3 -B -I tools/donation_in_stuck.py TRACE_DIR [TRACE_DIR ...]
"""
import json
import sys
from pathlib import Path

import numpy as np

KEYS = ("t", "donation_shares", "donation_unlocked", "total_supply", "vp", "lp_xcp_profit", "price_scale", "p_cex",
        "yb_releverage_trades")


def load(d: Path) -> dict[str, np.ndarray]:
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    return {k: np.array([float(r[k]) if r.get(k) is not None else np.nan for r in rows]) for k in KEYS}


def check(d: Path) -> None:
    s = load(d)
    ds = np.diff(s["donation_shares"])
    up = ds > 0
    down = ds < 0
    moved = np.diff(s["price_scale"]) != 0
    lev = np.diff(s["yb_releverage_trades"]) > 0
    months = s["t"][1:].astype("datetime64[s]").astype("datetime64[M]")
    sup = s["total_supply"][1:]
    print(f"== {d}")
    print(f"{'month':8s} {'gap':>7s} {'LEVAMM fills':>12s} {'donations':>9s} {'burns':>6s} {'donated bp':>10s} "
          f"{'unlocked bp':>11s} {'buffer bp':>9s} {'ps moves':>8s}")
    for m in np.unique(months):
        k = months == m
        last = np.flatnonzero(k)[-1] + 1
        print(f"{str(m):8s} {100 * (s['price_scale'][last] / s['p_cex'][last] - 1):+6.1f}% {lev[k].sum():12d} "
              f"{up[k].sum():9d} {down[k].sum():6d} {1e4 * np.mean(s['donation_shares'][1:][k] / sup[k]):10.2f} "
              f"{1e4 * np.mean(s['donation_unlocked'][1:][k] / sup[k]):11.2f} "
              f"{1e4 * np.median(s['vp'][1:][k] / s['lp_xcp_profit'][1:][k] - 1):9.1f} {moved[k].sum():8d}")
    print()


if __name__ == "__main__":
    for t in sys.argv[1:]:
        check(Path(t))
