"""Live TRD of yb-WETH, and a check of tools/trd.py against the contracts (read-only eth_call, public archive RPCs).

At each sample block: the contract TRD = LT.preview_withdraw(1e18) / LT.pricePerShare() - 1 (WETH has 18 decimals, so
no scaling), and the same TRD recomputed by tools/trd.py from raw state (pool balances, D, price_scale, totalSupply,
virtual_price, fee(); AMM.get_state() collateral and debt; the crvUSD aggregator price). Agreement validates the
formula used on the simulated traces. Samples every 3 days from the pool's first state in the study window to now.

usage: /usr/bin/python3 -B -I tools/onchain_trd.py   -> stdout and .tools/tmp/onchain_trd.json
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keccak import selector  # noqa: E402
from onchain_peg_and_apy import LT, POLICY_1525, rpc  # noqa: E402

POOL = "0x656341Ef90b622c6634e0573772FfB7f3669b9f3"
AMM = "0x5f8D24F33Cc5a1D5D1bf012261E6A2214C92233c"
OUT = Path(__file__).resolve().parents[1] / ".tools" / "tmp" / "onchain_trd.json"
START = 1779494400  # 2026-05-23 00:00 UTC (the pool's first reads in tools/onchain_reality_check.py)
STEP = 3 * 86400


def call(to: str, sig: str, block: int, arg: int | None = None) -> str:
    data = selector(sig) + (f"{arg:064x}" if arg is not None else "")
    return rpc("eth_call", [{"to": to, "data": data}, hex(block)])


def word(h: str, i: int = 0) -> int:
    return int(h[2 + 64 * i: 2 + 64 * (i + 1)], 16)


def read(block: int, agg: str) -> dict:
    st = call(AMM, "get_state()", block)
    r = {
        "block": block,
        "pps": word(call(LT, "pricePerShare()", block)) / 1e18,
        "preview": word(call(LT, "preview_withdraw(uint256)", block, 10 ** 18)) / 1e18,
        "b0": word(call(POOL, "balances(uint256)", block, 0)) / 1e18,
        "b1": word(call(POOL, "balances(uint256)", block, 1)) / 1e18,
        "D": word(call(POOL, "D()", block)) / 1e18,
        "price_scale": word(call(POOL, "price_scale()", block)) / 1e18,
        "price_oracle": word(call(POOL, "price_oracle()", block)) / 1e18,
        "supply": word(call(POOL, "totalSupply()", block)) / 1e18,
        "vp": word(call(POOL, "virtual_price()", block)) / 1e18,
        "A": word(call(POOL, "A()", block)),
        "fee": word(call(POOL, "fee()", block)) / 1e10,
        "collateral": word(st, 0) / 1e18,
        "debt": word(st, 1) / 1e18,
        "agg": word(call(agg, "price()", block)) / 1e18,
    }
    r["trd_contract"] = r["preview"] / r["pps"] - 1
    return r


def main() -> None:
    from trd import trd  # noqa: PLC0415 (numpy import: only needed here)
    head = int(rpc("eth_blockNumber", []), 16)
    head_ts = int(rpc("eth_getBlockByNumber", [hex(head), False])["timestamp"], 16)
    agg = "0x" + rpc("eth_call", [{"to": POLICY_1525, "data": selector("AGGREGATOR()")}, "latest"])[-40:]
    rows = []
    for ts in list(range(START, head_ts, STEP)) + [head_ts]:
        b = head - (head_ts - ts) // 12
        try:
            r = read(b, agg)
        except Exception as err:  # noqa: BLE001
            print(f"{time.strftime('%Y-%m-%d', time.gmtime(ts))} block {b}: {err}", flush=True)
            continue
        p_lp = 2 * r["vp"] * r["price_scale"] ** 0.5 * r["agg"]
        r["trd_model"] = float(trd(r["b0"], r["b1"], r["price_scale"], r["D"], r["supply"], p_lp, r["agg"],
                                   r["collateral"], r["debt"], float(r["A"]), liq_fee=r["fee"]))
        r.update(ts=ts, utc=time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts)))
        rows.append(r)
        print(f"{r['utc']} block {b}  ps {r['price_scale']:8.1f} po {r['price_oracle']:8.1f}  "
              f"gap {100 * (r['price_scale'] / r['price_oracle'] - 1):+6.2f}%  fee {1e4 * r['fee']:5.0f}bp  "
              f"TRD contract {1e4 * r['trd_contract']:+8.2f} bp  model {1e4 * r['trd_model']:+8.2f} bp", flush=True)
    OUT.write_text(json.dumps({"aggregator": agg, "rows": rows}, indent=1))
    d = [1e4 * (r["trd_model"] - r["trd_contract"]) for r in rows]
    if d:
        print(f"model - contract over {len(d)} samples: max |diff| {max(abs(x) for x in d):.3f} bp")


if __name__ == "__main__":
    main()
