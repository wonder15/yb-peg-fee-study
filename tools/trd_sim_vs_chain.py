"""Simulated TRD vs the live LT's TRD over their common period (2026-05-29 .. 2026-11-09).

Chain: .tools/tmp/onchain_trd.json (tools/onchain_trd.py: preview_withdraw / pricePerShare - 1, every 3 days).
Simulation: hourly TRD of case 0 (the native fee the live pool ran until 2026-10-29) is not computed; case 2 and the
case 3J arms are (study/runs/*/trd.npz). Reports, at the chain's sample times, the chain TRD and the simulated TRD
(median and 10-90% over the 20 validation paths), plus the time-mean discount and the worst discount of each.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/trd_sim_vs_chain.py -> study/runs/c3j_trd_vs_chain.txt
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3j_report import arms, series  # noqa: E402


def main() -> None:
    chain = json.loads((ROOT / ".tools/tmp/onchain_trd.json").read_text())["rows"]
    A = arms()
    S = {lab: series(run, idx) for lab, (run, _, idx) in A.items() if lab in ("case 1", "case 2", "J")}
    t = S["case 2"]["t"]
    rows = [r for r in chain if t[0] <= r["ts"] <= t[-1]]
    out = [f"{'date':10s} {'chain TRD':>10s} " + " ".join(f"{lab + ' median [p10, p90]':>30s}" for lab in S)]
    for r in rows:
        i = int(np.searchsorted(t, r["ts"]))
        cols = []
        for lab in S:
            v = 1e4 * S[lab]["trd"][:, min(i, len(t) - 1)].astype(float)
            cols.append(f"{np.median(v):+9.1f} [{np.percentile(v, 10):+7.1f}, {np.percentile(v, 90):+7.1f}]")
        out.append(f"{r['utc'][:10]:10s} {1e4 * r['trd_contract']:+9.1f}  " + " ".join(f"{c:>30s}" for c in cols))
    ch = np.array([1e4 * r["trd_contract"] for r in rows])
    out.append("")
    out.append(f"over these {len(rows)} sample times: chain mean discount {np.maximum(0, -ch).mean():.1f} bp, worst "
               f"{-ch.min():.1f} bp")
    a, b = int(np.searchsorted(t, rows[0]["ts"])), int(np.searchsorted(t, rows[-1]["ts"]))
    for lab in S:
        d = 1e4 * np.maximum(0, -S[lab]["trd"][:, a:b + 1].astype(float))
        out.append(f"   {lab:8s} hourly, same period: mean discount {d.mean():.1f} bp (path range "
                   f"{d.mean(axis=1).min():.1f}-{d.mean(axis=1).max():.1f}), worst {d.max():.0f} bp")
    (ROOT / "study/runs/c3j_trd_vs_chain.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
