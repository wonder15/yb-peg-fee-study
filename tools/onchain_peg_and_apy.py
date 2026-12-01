"""Two on-chain checks of the thesis' factual claims (read-only eth_call, public archive RPCs):

1. crvUSD now: the YieldBasis crvUSD aggregator that policy 1525 reads (policy.AGGREGATOR(): price(), last_price()).
2. Realised yb-WETH performance around the policy changes: LT.pricePerShare() sampled daily from 2026-10-01 to now,
   with the annualised growth over each regime (case 0 native until vote 1508 executed 2026-10-29 11:38 UTC, case 1
   until vote 1525 executed 2026-11-21 18:26 UTC, case 2 after). pricePerShare is LT's own valuation (in WETH,
   per LT), the same quantity the yb-llamalend scripts port (LT.pricePerShare).

usage: /usr/bin/python3 -B -I tools/onchain_peg_and_apy.py   -> stdout and .tools/tmp/onchain_peg_and_apy.json
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keccak import selector  # noqa: E402

RPCS = ["https://eth.drpc.org", "https://1rpc.io/eth"]
POLICY_1525 = "0xC4561F25034Bc70CED5f034E863dD150f2bA763a"
LT = "0x2B9c9f3BdcEb5d8E36a4704F08a78Fca53343cEa"
VOTE_1508 = 1793273939  # 2026-10-29 11:38:59 UTC execution
VOTE_1525 = 1795285571  # 2026-11-21 18:26:11 UTC execution
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_peg_and_apy.json"
DAY = 86400


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for _ in range(3):
        for url in RPCS:
            try:
                req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "yb-sim-study"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    out = json.load(r)
                if "result" in out:
                    return out["result"]
                last = out.get("error")
            except Exception as err:  # noqa: BLE001
                last = err
            time.sleep(0.4)
    raise RuntimeError(f"{method}: {last}")


def call(to, sig, block="latest"):
    tag = block if isinstance(block, str) else hex(block)
    return rpc("eth_call", [{"to": to, "data": selector(sig)}, tag])


def u256(hexstr, word=0):
    return int(hexstr[2 + 64 * word: 2 + 64 * (word + 1)], 16)


def block_at(ts, lo=26_000_000):
    hi = int(rpc("eth_blockNumber", []), 16)
    while lo < hi:
        mid = (lo + hi) // 2
        if int(rpc("eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def main():
    out = {}
    head = int(rpc("eth_blockNumber", []), 16)
    head_ts = int(rpc("eth_getBlockByNumber", [hex(head), False])["timestamp"], 16)
    agg = "0x" + call(POLICY_1525, "AGGREGATOR()")[-40:]
    price = u256(call(agg, "price()")) / 1e18
    last = u256(call(agg, "last_price()")) / 1e18
    last_ts = u256(call(agg, "last_timestamp()"))
    out["crvusd_now"] = {"block": head, "utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime(head_ts)), "aggregator": agg,
                         "price": price, "last_price": last,
                         "last_price_utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime(last_ts))}
    print(f"crvUSD aggregator {agg} at block {head} ({out['crvusd_now']['utc']} UTC): price() {price:.6f} "
          f"({(price - 1) * 1e4:+.1f} bp), last_price() {last:.6f} ({(last - 1) * 1e4:+.1f} bp, "
          f"stored {out['crvusd_now']['last_price_utc']})", flush=True)

    start = 1790812800  # 2026-10-01 00:00 UTC
    series, b = [], 26_100_000
    for ts in list(range(start, head_ts, DAY)) + [head_ts]:
        b = block_at(ts, lo=b) if ts != head_ts else head
        pps = u256(call(LT, "pricePerShare()", b)) / 1e18
        series.append({"ts": ts, "utc": time.strftime("%Y-%m-%d", time.gmtime(ts)), "block": b, "pps": pps})
        print(f"  {series[-1]['utc']}  block {b}  pricePerShare {pps:.6f}", flush=True)
    out["pps"] = series

    def regime(a, z, label):
        pts = [p for p in series if a <= p["ts"] <= z]
        if len(pts) < 2:
            return
        g = pts[-1]["pps"] / pts[0]["pps"]
        years = (pts[-1]["ts"] - pts[0]["ts"]) / (365 * DAY)
        out.setdefault("regimes", {})[label] = {"from": pts[0]["utc"], "to": pts[-1]["utc"], "days": years * 365,
                                                "growth": g - 1, "apy": g ** (1 / years) - 1}
        r = out["regimes"][label]
        print(f"{label:34s} {r['from']} .. {r['to']}  {r['days']:5.1f} d  growth {r['growth']:+.4%}  "
              f"annualised {r['apy']:+.2%}", flush=True)

    regime(start, VOTE_1508, "case 0 native (to vote 1508)")
    regime(VOTE_1508, VOTE_1525, "case 1 policy 1508 (to vote 1525)")
    regime(VOTE_1525, head_ts, "case 2 policy 1525 (to now)")
    OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
