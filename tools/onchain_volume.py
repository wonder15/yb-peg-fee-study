"""Real swap volume of the yb-WETH pool vs the simulated arbitrage volume (read-only, public RPCs).

The simulator's only pool traders are the arbitrageur and the LevAMM actor; there is no organic (aggregator/user)
flow. If the real pool trades much more than the simulated arbitrageur, the model misses fee income that refills the
rebalance budget (vp above lp_xcp_profit), which would make 'stuck' episodes more frequent in the model than in
reality. This samples TokenExchange events in a few 1,000-block windows (eth_getLogs 50 blocks per query on the free
endpoint), sums tokens sold in crvUSD terms and counts swaps per day.

usage: /usr/bin/python3 -B -I tools/onchain_volume.py   -> stdout and .tools/tmp/onchain_volume.json
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

POOL = "0x656341Ef90b622c6634e0573772FfB7f3669b9f3"
TOPIC = "0x143f1f8e861fbdeddd5b46e844b7d3ac7b86a122f36e8c463859ee6811b1f29c"
URL = "https://eth.drpc.org"
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_volume.json"
WINDOWS = {"2026-09-15": 25_990_000, "2026-10-15": 26_205_000, "2026-11-28": 26_516_000}  # start blocks (~)
SPAN = 1800  # blocks per window: 6 hours


def rpc(method: str, params: list):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for attempt in range(4):
        try:
            req = urllib.request.Request(URL, body, {"Content-Type": "application/json", "User-Agent": "yb-sim-study"})
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.load(r)
            if "result" in out:
                return out["result"]
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1 + attempt)
    raise RuntimeError(method)


def main() -> None:
    res = {}
    for label, start in WINDOWS.items():
        logs = []
        for lo in range(start, start + SPAN, 50):
            logs += rpc("eth_getLogs", [{"address": POOL, "topics": [TOPIC], "fromBlock": hex(lo),
                                         "toBlock": hex(lo + 49)}])
        vol, n = 0.0, 0
        senders = {}
        for lg in logs:
            data = lg["data"][2:]
            w = [int(data[i:i + 64], 16) for i in range(0, len(data), 64)]
            sold_id, sold, bought_id, bought, _fee, ps = w[0], w[1], w[2], w[3], w[4], w[5]
            crv = sold / 1e18 if sold_id == 0 else bought / 1e18
            vol += crv
            n += 1
            buyer = "0x" + lg["topics"][1][-40:]
            senders[buyer] = senders.get(buyer, 0) + 1
        hours = SPAN * 12 / 3600
        res[label] = {"swaps": n, "crvusd_volume": vol, "hours": hours, "swaps_per_day": n * 24 / hours,
                      "volume_per_day": vol * 24 / hours, "top_senders": sorted(senders.items(), key=lambda kv: -kv[1])[:5]}
        print(f"{label}: {n} swaps in {hours:.0f} h -> {n * 24 / hours:.0f} swaps/day, "
              f"{vol * 24 / hours / 1e6:.2f} M crvUSD/day; distinct senders {len(senders)}; "
              f"top {res[label]['top_senders'][:3]}", flush=True)
    OUT.write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
