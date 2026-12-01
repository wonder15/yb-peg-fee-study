"""Simulation vs the live pool over their common period (pool live since ~2026-05-23; data ends 2026-11-09).

For each on-chain sample (.tools/tmp/onchain_reality_check.json: price_scale, price_oracle, virtual_price,
xcp_profit, lp_xcp_profit every 3 days), print the chain's price_scale vs the Binance ETH price at that time, next to
each simulated case's price_scale, gap, and rebalance buffer vp_boosted / lp_xcp_profit - 1.

Note: the live pool ran the native fee (case 0) until 2026-10-29, policy 1508 (case 1) until 2026-11-21, then 1525.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/sim_vs_chain.py
output: study/runs/sim_vs_chain.txt (also printed)
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CHAIN = ROOT / ".tools/tmp/onchain_reality_check.json"
TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
RUNS = {"case 0 native": ROOT / "study/runs/case0_pre_propamm/trace",
        "case 2 (1525)": ROOT / "study/runs/case2_repro/trace"}
KEYS = ("t", "price_scale", "p_cex", "vp_boosted", "lp_xcp_profit", "vp", "xcp")


def load(d: Path) -> dict[str, np.ndarray]:
    cache = d / "chain_keys.npz"
    if cache.exists():
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    rows = json.loads(next(d.glob("*.trace.json")).read_text())
    s = {k: np.array([float(r[k]) if r.get(k) is not None else np.nan for r in rows]) for k in KEYS}
    np.savez(cache, **s)
    return s


def main() -> None:
    chain = [r for r in json.loads(CHAIN.read_text())["series"] if r.get("virtual_price", 0) > 0.5]
    with np.load(TAPE) as z:
        price = z["price"]
        t0 = float(np.asarray(z["t0"]).ravel()[0])
    px = (price[:, 1] if price.ndim == 2 else price).astype(float)
    sims = {k: load(v) for k, v in RUNS.items()}
    out: list[str] = []
    p = out.append
    p("Chain vs simulation, every 3 days (gap = price_scale / Binance ETH - 1; buffer = vp_boosted/lp_xcp_profit - 1)")
    hdr = f"{'date':10s} {'ETH':>7s} | {'chain ps':>8s} {'gap':>6s} {'buffer':>7s} |"
    for k in sims:
        hdr += f" {k + ' ps':>16s} {'gap':>6s} {'buffer':>7s} |"
    p(hdr)
    gaps = {"chain": [], **{k: [] for k in sims}}
    for r in chain:
        ts = r["ts"]
        i = int((ts - t0) // 12)
        if i < 0 or i >= len(px):
            continue
        eth = px[i]
        gc = 100 * (r["price_scale"] / eth - 1)
        buf_c = 1e4 * (r["virtual_price"] / r["lp_xcp_profit"] - 1) if r.get("lp_xcp_profit") else np.nan
        line = f"{np.datetime_as_string(np.datetime64(int(ts), 's'), unit='D'):10s} {eth:7.0f} | " \
               f"{r['price_scale']:8.0f} {gc:+5.1f}% {buf_c:6.0f}bp |"
        gaps["chain"].append(abs(gc))
        for k, s in sims.items():
            j = int(np.searchsorted(s["t"], ts)) - 1
            g = 100 * (s["price_scale"][j] / eth - 1)
            buf = 1e4 * (s["vp_boosted"][j] / s["lp_xcp_profit"][j] - 1)
            gaps[k].append(abs(g))
            line += f" {s['price_scale'][j]:16.0f} {g:+5.1f}% {buf:6.0f}bp |"
        p(line)
    p("")
    for k, v in gaps.items():
        v = np.array(v)
        p(f"{k:16s} |gap| mean {v.mean():5.2f}%  max {v.max():5.2f}%  share of samples > 5%: {100 * np.mean(v > 5):4.0f}%")
    (ROOT / "study/runs/sim_vs_chain.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
