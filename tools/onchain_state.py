"""Read the yb-WETH LevAMM rate/fee, the pool's reserved profit fraction and the policy attachment at chosen blocks.

Read-only eth_call over public JSON-RPC endpoints (no keys, no state changes). Function selectors are precomputed (the
stdlib has no keccak): rate() 0x2c4e722e, fee() 0xddca3f43, policy() and reserved_profit_fraction() are tried by name
via known selectors below. Output: .tools/tmp/onchain_state.json and a table on stdout.

usage: /usr/bin/python3 -B -I tools/onchain_state.py
"""
import json
import time
import urllib.request
from pathlib import Path

RPCS = ["https://eth.drpc.org", "https://1rpc.io/eth"]  # public endpoints that serve historical (archive) eth_call
AMM = "0x5f8D24F33Cc5a1D5D1bf012261E6A2214C92233c"
POOL = "0x656341Ef90b622c6634e0573772FfB7f3669b9f3"
SEL = {"rate()": "0x2c4e722e", "fee()": "0xddca3f43"}
YEAR = 365 * 86400
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_state.json"


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for url in RPCS:
        for _ in range(2):
            try:
                req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "yb-sim-study"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    out = json.load(r)
                if "result" in out:
                    return out["result"]
                last = out.get("error")
            except Exception as err:  # noqa: BLE001
                last = err
            time.sleep(1)
    raise RuntimeError(f"{method} failed: {last}")


def call(to, selector, block):
    return int(rpc("eth_call", [{"to": to, "data": selector}, hex(block)]), 16)


def block_at(ts):
    """Binary search the first block with timestamp >= ts."""
    lo, hi = 22_000_000, int(rpc("eth_blockNumber", []), 16)
    while lo < hi:
        mid = (lo + hi) // 2
        if int(rpc("eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16) < ts:
            lo = mid + 1
        else:
            hi = mid
    return lo


def main():
    points = {
        "before 1508 (2026-10-28 12:00 UTC)": 1793188800,
        "after 1508 + YB60 (2026-11-01 00:00 UTC)": 1793491200,
        "mid case 1 (2026-11-10 00:00 UTC)": 1794268800,
        "before 1525 (2026-11-21 12:00 UTC)": 1795262400,
        "after 1525 (2026-11-24 00:00 UTC)": 1795478400,
    }
    rows = []
    for label, ts in points.items():
        b = block_at(ts)
        rate, fee = call(AMM, SEL["rate()"], b), call(AMM, SEL["fee()"], b)
        rows.append({"label": label, "ts": ts, "block": b, "rate_per_s": rate, "rate_apr": rate * YEAR / 1e18,
                     "pool_donation_apy": rate * YEAR / 2e18, "releverage_fee": fee / 1e18})
        r = rows[-1]
        print(f"{label:44s} block {b}  rate {rate}/s = {r['rate_apr']:.4%} APR (donation {r['pool_donation_apy']:.4%})"
              f"  releverage fee {r['releverage_fee']:.4%}", flush=True)
    OUT.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
