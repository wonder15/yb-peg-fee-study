"""Event-level view of donations in one month of a trace: every change of donation_shares, with supply, the unlocked
amount, vp, lp_xcp_profit and price_scale. Used to check whether refuel donations accumulate while the pool is stuck.

usage (from curve-fx-optimization): uv run --no-sync python -B ../../tools/donation_detail.py TRACE_DIR YYYY-MM [N]
"""
import json
import sys
import time
from pathlib import Path


def main() -> None:
    d, month = Path(sys.argv[1]), sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    prev = None
    shown = 0
    for r in rows:
        if time.strftime("%Y-%m", time.gmtime(r["t"])) != month:
            prev = r
            continue
        if prev is not None and (r["donation_shares"] != prev["donation_shares"] or r["price_scale"] != prev["price_scale"]):
            sup = r["total_supply"]
            print(f"{time.strftime('%m-%d %H:%M', time.gmtime(r['t']))}  don {1e4 * r['donation_shares'] / sup:6.2f}bp "
                  f"(d {1e4 * (r['donation_shares'] - prev['donation_shares']) / sup:+6.2f})  unlocked "
                  f"{1e4 * r['donation_unlocked'] / sup:5.2f}bp  supply d {1e4 * (sup / prev['total_supply'] - 1):+6.2f}bp  "
                  f"vp/lp_xcp {1e4 * (r['vp'] / r['lp_xcp_profit'] - 1):5.2f}bp  vp_boost/vp {1e4 * (r['vp_boosted'] / r['vp'] - 1):5.2f}bp  "
                  f"ps {r['price_scale']:.1f} ({1e4 * (r['price_scale'] / prev['price_scale'] - 1):+5.1f}bp) cex {r['p_cex']:.1f}")
            shown += 1
            if shown >= n:
                break
        prev = r


if __name__ == "__main__":
    main()
