"""Two reality checks against the live yb-WETH pool (read-only, public RPCs):

1. Does the real pool's price_scale ever trail ETH for weeks, as the simulator's 'stuck' runs do? Samples
   price_scale(), price_oracle(), virtual_price(), xcp_profit() and lp_xcp_profit() every 3 days from the pool's first
   block in the study window (or as far back as the RPC serves) to now. Compares price_scale with price_oracle (the
   pool's own EMA of its trade price, a market proxy that needs no external data).
2. What does a swap on this pool cost an arbitrageur in gas? Reads the receipts of recent TokenExchange events
   (gasUsed x effectiveGasPrice), converted at the pool's price_oracle into crvUSD.

usage: /usr/bin/python3 -B -I tools/onchain_reality_check.py   -> stdout and .tools/tmp/onchain_reality_check.json
"""
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from onchain_peg_and_apy import block_at, call, rpc, u256  # noqa: E402

POOL = "0x656341Ef90b622c6634e0573772FfB7f3669b9f3"
TOKEN_EXCHANGE = "0x143f1f8e861fbdeddd5b46e844b7d3ac7b86a122f36e8c463859ee6811b1f29c"
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_reality_check.json"
SIGS = ("price_scale()", "price_oracle()", "virtual_price()", "xcp_profit()", "lp_xcp_profit()")


def read(block: int) -> dict:
    row = {}
    for sig in SIGS:
        try:
            row[sig[:-2]] = u256(call(POOL, sig, block)) / 1e18
        except Exception:  # noqa: BLE001 - lp_xcp_profit may not exist on this pool version
            row[sig[:-2]] = None
    return row


def series(start_ts: int, step_days: int) -> list[dict]:
    head = int(rpc("eth_blockNumber", []), 16)
    head_ts = int(rpc("eth_getBlockByNumber", [hex(head), False])["timestamp"], 16)
    rows, skipped = [], 0
    for ts in range(start_ts, head_ts, step_days * 86400):
        b = head - (head_ts - ts) // 12  # post-merge slots are 12 s; a few missed slots shift this by minutes only
        try:
            r = read(b)
        except Exception as err:  # noqa: BLE001
            print(f"{time.strftime('%Y-%m-%d', time.gmtime(ts))} block {b}: {err}", flush=True)
            continue
        if not r.get("price_scale"):
            skipped += 1
            if skipped % 10 == 1:
                print(f"{time.strftime('%Y-%m-%d', time.gmtime(ts))} block {b}: pool not deployed yet", flush=True)
            continue
        r.update(ts=ts, block=b)
        rows.append(r)
        gap = 100 * (r["price_scale"] / r["price_oracle"] - 1)
        lxp = r["lp_xcp_profit"]
        print(f"{time.strftime('%Y-%m-%d', time.gmtime(ts))} block {b}  price_scale {r['price_scale']:9.2f}  "
              f"price_oracle {r['price_oracle']:9.2f}  gap {gap:+6.2f}%  vp {r['virtual_price']:.5f}  "
              f"xcp_profit {r['xcp_profit']:.5f}  lp_xcp_profit {lxp if lxp is None else f'{lxp:.5f}'}", flush=True)
    return rows


def gas_costs(n_blocks: int = 50_000, max_tx: int = 60) -> list[dict]:
    head = int(rpc("eth_blockNumber", []), 16)
    logs = []
    for lo in range(head - n_blocks, head, 10_000):
        try:
            logs += rpc("eth_getLogs", [{"address": POOL, "topics": [TOKEN_EXCHANGE],
                                         "fromBlock": hex(lo), "toBlock": hex(min(head, lo + 9_999))}])
        except Exception as err:  # noqa: BLE001
            print("getLogs", lo, err, flush=True)
    print(f"TokenExchange events in the last {n_blocks} blocks: {len(logs)}", flush=True)
    out, seen = [], set()
    for log in logs[-max_tx:]:
        tx = log["transactionHash"]
        if tx in seen:
            continue
        seen.add(tx)
        rc = rpc("eth_getTransactionReceipt", [tx])
        b = int(rc["blockNumber"], 16)
        eth = int(rc["gasUsed"], 16) * int(rc["effectiveGasPrice"], 16) / 1e18
        p = u256(call(POOL, "price_oracle()", b)) / 1e18
        out.append({"tx": tx, "block": b, "gas_used": int(rc["gasUsed"], 16),
                    "gwei": int(rc["effectiveGasPrice"], 16) / 1e9, "eth": eth, "crvusd": eth * p})
    return out


def main() -> None:
    start = int(time.mktime(time.strptime("2025-03-24", "%Y-%m-%d"))) - time.timezone
    rows = series(start, 3)
    gas = gas_costs()
    if gas:
        c = [g["crvusd"] for g in gas]
        print(f"swap gas cost (crvUSD), {len(c)} txs: median {statistics.median(c):.2f}, "
              f"p25 {statistics.quantiles(c, n=4)[0]:.2f}, p75 {statistics.quantiles(c, n=4)[2]:.2f}, "
              f"max {max(c):.2f}; median gasUsed {statistics.median(g['gas_used'] for g in gas):.0f}, "
              f"median gwei {statistics.median(g['gwei'] for g in gas):.3f}")
    OUT.write_text(json.dumps({"series": rows, "gas": gas}, indent=1))


if __name__ == "__main__":
    main()
