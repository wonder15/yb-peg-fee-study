"""What does one arbitrage swap on the yb-WETH pool cost in gas? (read-only, public RPCs)

Finds recent TokenExchange events of the pool (eth_getLogs in chunks small enough for each public endpoint), reads
each transaction's receipt (gasUsed x effectiveGasPrice) and values it in crvUSD at the pool's price_oracle in that
block. Also prints the base fee distribution over the same blocks, since gas price, not gas used, is the swing factor.

usage: /usr/bin/python3 -B -I tools/onchain_gas.py [BLOCKS=100000]  -> stdout and .tools/tmp/onchain_gas.json
"""
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keccak import selector  # noqa: E402

POOL = "0x656341Ef90b622c6634e0573772FfB7f3669b9f3"
TOPIC = "0x143f1f8e861fbdeddd5b46e844b7d3ac7b86a122f36e8c463859ee6811b1f29c"  # TokenExchange(address,uint256x6)
# (endpoint, max block range per eth_getLogs)
ENDPOINTS = [("https://ethereum-rpc.publicnode.com", 5000), ("https://1rpc.io/eth", 1000),
             ("https://eth.llamarpc.com", 2000), ("https://eth.drpc.org", 50)]
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_gas.json"


def rpc(url: str, method: str, params: list):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "yb-sim-study"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "result" not in out:
        raise RuntimeError(out.get("error"))
    return out["result"]


def main(n_blocks: int) -> None:
    url, span = None, None
    for u, s in ENDPOINTS:
        try:
            head = int(rpc(u, "eth_blockNumber", []), 16)
            rpc(u, "eth_getLogs", [{"address": POOL, "topics": [TOPIC], "fromBlock": hex(head - s + 1), "toBlock": hex(head)}])
            url, span = u, s
            break
        except Exception as err:  # noqa: BLE001
            print(f"{u}: {err}", flush=True)
    if url is None:
        raise SystemExit("no endpoint serves eth_getLogs")
    print(f"using {url}, {span} blocks per query", flush=True)
    logs = []
    for hi in range(head, head - n_blocks, -span):
        try:
            logs += rpc(url, "eth_getLogs", [{"address": POOL, "topics": [TOPIC],
                                              "fromBlock": hex(hi - span + 1), "toBlock": hex(hi)}])
        except Exception as err:  # noqa: BLE001
            print(f"  logs {hi}: {err}", flush=True)
            time.sleep(1)
        if len(logs) >= 120:
            break
    print(f"TokenExchange events found: {len(logs)} (back to block {hi - span + 1})", flush=True)
    rows, seen = [], set()
    readers = [u for u, _ in ENDPOINTS if u != url] + [url]  # receipts may be blocked where logs are served

    def read(method: str, params: list):
        last = None
        for u in readers:
            try:
                return rpc(u, method, params)
            except Exception as err:  # noqa: BLE001
                last = err
        raise RuntimeError(last)

    for log in logs:
        tx = log["transactionHash"]
        if tx in seen:
            continue
        seen.add(tx)
        try:
            rc = read("eth_getTransactionReceipt", [tx])
            b = int(rc["blockNumber"], 16)
            blk = read("eth_getBlockByNumber", [hex(b), False])
            po = int(read("eth_call", [{"to": POOL, "data": selector("price_oracle()")}, hex(b)])[:66], 16) / 1e18
        except Exception as err:  # noqa: BLE001
            print(f"  receipt {tx}: {err}", flush=True)
            continue
        gas, gwei = int(rc["gasUsed"], 16), int(rc["effectiveGasPrice"], 16) / 1e9
        base = int(blk.get("baseFeePerGas", "0x0"), 16) / 1e9
        eth = gas * gwei / 1e9
        rows.append({"tx": tx, "block": b, "ts": int(blk["timestamp"], 16), "gas_used": gas, "gwei": gwei,
                     "base_gwei": base, "eth": eth, "eth_price": po, "crvusd": eth * po,
                     "n_logs_in_tx": sum(1 for x in rc["logs"])})
    if not rows:
        raise SystemExit("no receipts")
    c = sorted(r["crvusd"] for r in rows)
    q = statistics.quantiles(c, n=10)
    print(f"swaps: {len(rows)} txs, {time.strftime('%Y-%m-%d', time.gmtime(min(r['ts'] for r in rows)))} .. "
          f"{time.strftime('%Y-%m-%d', time.gmtime(max(r['ts'] for r in rows)))}")
    print(f"gas cost per swap tx (crvUSD): p10 {q[0]:.3f}  median {statistics.median(c):.3f}  p90 {q[8]:.3f}  "
          f"max {c[-1]:.3f}")
    print(f"gasUsed median {statistics.median(r['gas_used'] for r in rows):.0f} (p10 {statistics.quantiles([r['gas_used'] for r in rows], n=10)[0]:.0f}, "
          f"p90 {statistics.quantiles([r['gas_used'] for r in rows], n=10)[8]:.0f}); effective gwei median "
          f"{statistics.median(r['gwei'] for r in rows):.3f}; base fee median {statistics.median(r['base_gwei'] for r in rows):.3f}")
    OUT.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    args = dict(a.split("=", 1) for a in sys.argv[1:])
    main(int(args.get("BLOCKS", "100000")))
