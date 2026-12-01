"""Gas price over the study window: the base fee of one block every 12 hours, 2025-03-24 .. 2026-11-09, and the implied
cost of an arbitrage swap in crvUSD at that time's ETH price (Binance tape).

gasUsed per swap: measured on the live pool (tools/onchain_gas.py, 119 recent swap txs): p10 306k, median 1.05M.
Priority fee: assumed 0.05 gwei on top of the base fee (recent swaps paid effective = base + ~0).

usage: /usr/bin/python3 -B -I tools/onchain_basefee.py  -> stdout and .tools/tmp/onchain_basefee.json
"""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RPCS = ["https://eth.drpc.org", "https://ethereum-rpc.publicnode.com", "https://1rpc.io/eth"]
OUT = ROOT / ".tools" / "tmp" / "onchain_basefee.json"
START, END, STEP = 1742774400, 1794182388, 12 * 3600
PRIORITY_GWEI = 0.05


def rpc(method: str, params: list):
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
            time.sleep(0.3)
    raise RuntimeError(f"{method}: {last}")


def main() -> None:
    head = int(rpc("eth_blockNumber", []), 16)
    head_ts = int(rpc("eth_getBlockByNumber", [hex(head), False])["timestamp"], 16)
    rows = []
    for ts in range(START, END, STEP):
        b = head - (head_ts - ts) // 12
        try:
            blk = rpc("eth_getBlockByNumber", [hex(b), False])
        except Exception as err:  # noqa: BLE001
            print(f"{ts}: {err}", flush=True)
            continue
        rows.append({"ts": int(blk["timestamp"], 16), "block": b, "base_gwei": int(blk["baseFeePerGas"], 16) / 1e9})
        if len(rows) % 100 == 0:
            print(f"{len(rows)} samples, last {time.strftime('%Y-%m-%d', time.gmtime(rows[-1]['ts']))} "
                  f"base {rows[-1]['base_gwei']:.3f} gwei", flush=True)
    OUT.write_text(json.dumps(rows))
    g = [r["base_gwei"] for r in rows]
    q = statistics.quantiles(g, n=10)
    print(f"base fee over the window ({len(g)} samples): p10 {q[0]:.3f}  median {statistics.median(g):.3f}  "
          f"p90 {q[8]:.3f}  max {max(g):.2f} gwei")


if __name__ == "__main__":
    main()
