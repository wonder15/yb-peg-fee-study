"""Read the yb-WETH Twocrypto pool's fee/policy settings at the case boundary blocks (read-only eth_call).

usage: /usr/bin/python3 -B -I tools/onchain_pool.py   -> stdout and .tools/tmp/onchain_pool.json
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keccak import selector  # noqa: E402

POOL = "0x656341Ef90b622c6634e0573772FfB7f3669b9f3"
RPCS = ["https://eth.drpc.org", "https://1rpc.io/eth"]
SIGS = ["reserved_profit_fraction()", "policy()", "policy_contract()", "mid_fee()", "out_fee()", "fee_gamma()",
        "A()", "ma_time()", "admin_fee()", "adjustment_step()", "donation_duration()", "donation_shares_max_ratio()"]
BLOCKS = {"before 1508": 26291087, "after 1508": 26316189, "after 1525": 26481282}
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_pool.json"


def call(data, block):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call",
                       "params": [{"to": POOL, "data": data}, hex(block)]}).encode()
    for url in RPCS:
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "yb-sim-study"})
            with urllib.request.urlopen(req, timeout=30) as r:
                out = json.load(r)
            if "result" in out:
                return out["result"]
        except Exception:  # noqa: BLE001 - try the next endpoint
            pass
        time.sleep(0.5)
    return None


def main():
    table = {}
    for label, block in BLOCKS.items():
        row = {}
        for sig in SIGS:
            r = call(selector(sig), block)
            if r and len(r) >= 66:
                v = int(r[:66], 16)
                row[sig[:-2]] = hex(v) if "policy" in sig else v
        table[label] = {"block": block, **row}
        print(label, block, " | ".join(f"{k}={v}" for k, v in row.items()), flush=True)
    OUT.write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
