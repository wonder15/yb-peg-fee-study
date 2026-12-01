"""Case 0 (native fee, what the live pool ran until 2026-10-29) simulated TRD vs the live LT's TRD at the same times.
Needs study/runs/case0_pre_propamm/trd.npz (tools/trd_batch.py case0_pre_propamm).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/trd_case0_vs_chain.py
output: study/runs/c3j_trd_case0_vs_chain.txt
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    z = np.load(ROOT / "study/runs/case0_pre_propamm/trd.npz")
    t, tr = z["t"], z["trd"][0].astype(float)
    chain = json.loads((ROOT / ".tools/tmp/onchain_trd.json").read_text())["rows"]
    rows = [r for r in chain if t[0] <= r["ts"] <= min(t[-1], 1793304000)]  # the native-fee period on chain
    out = [f"{'date':10s} {'chain':>8s} {'case 0 sim':>10s}"]
    for r in rows:
        i = min(int(np.searchsorted(t, r["ts"])), len(t) - 1)
        out.append(f"{r['utc'][:10]:10s} {1e4 * r['trd_contract']:+8.1f} {1e4 * tr[i]:+10.1f}")
    ch = np.array([1e4 * r["trd_contract"] for r in rows])
    a, b = int(np.searchsorted(t, rows[0]["ts"])), int(np.searchsorted(t, rows[-1]["ts"]))
    d = 1e4 * np.maximum(0, -tr[a:b + 1])
    out.append(f"chain (native fee period, {len(rows)} samples): mean discount {np.maximum(0, -ch).mean():.1f} bp, "
               f"worst {-ch.min():.1f} bp")
    out.append(f"case 0 sim, same period hourly: mean discount {d.mean():.1f} bp, worst {d.max():.0f} bp; "
               f"full window mean {z['trd_mean_bp'][0]:.1f} bp, p99 {z['trd_p99_bp'][0]:.0f} bp")
    (ROOT / "study/runs/c3j_trd_case0_vs_chain.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
