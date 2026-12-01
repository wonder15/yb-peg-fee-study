"""Hourly LT.pricePerShare() around the 2026-10-29/30 jump, to time it to the block (read-only eth_call).

usage: /usr/bin/python3 -B -I tools/onchain_pps_hourly.py [FROM=2026-10-29T06] [HOURS=36]
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from onchain_peg_and_apy import LT, block_at, call, rpc, u256  # noqa: E402


def main(args: dict[str, str]) -> None:
    start = int(time.mktime(time.strptime(args.get("FROM", "2026-10-29T06"), "%Y-%m-%dT%H"))) - time.timezone
    hours = int(args.get("HOURS", "36"))
    b, prev = 26_290_000, None
    for h in range(hours + 1):
        ts = start + 3600 * h
        b = block_at(ts, lo=b)
        pps = u256(call(LT, "pricePerShare()", b)) / 1e18
        jump = "" if prev is None else f"  {(pps / prev - 1) * 1e4:+8.1f} bp"
        print(f"{time.strftime('%Y-%m-%d %H:%M', time.gmtime(ts))}  block {b}  pricePerShare {pps:.6f}{jump}", flush=True)
        prev = pps
    _ = rpc


if __name__ == "__main__":
    main(dict(a.split("=", 1) for a in sys.argv[1:]))
