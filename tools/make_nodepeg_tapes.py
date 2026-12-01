"""Counterfactual inputs: the finalist WETH block tape with crvUSD held at exactly $1 (no depeg), all else identical.

The tape's arb_price (the ETH price in crvUSD that the arbitrageur and the LevAMM trade at) is price[:, 1] / q, with q
the Curve crvUSD/USDC rate (scripts/data/rebuild_finalist_inputs.py: tape()). The counterfactual sets q = 1:
arb_price = price[:, 1]. The rate oracle (the aggregator policy 1525 divides by, and the YB book's LP oracle reads) is
set to 1 everywhere. The ETH/USDC path, volumes and the Pyth reports are untouched. Comparing a policy on the real and
counterfactual tapes isolates the effect of the depeg itself on volume, report delivery, rebalancing and APY.

Outputs (study/inputs/):
  eth-...-nodepeg.npz             with the rate-oracle arrays (all 1): for the peg-aware policy (case 2)
  eth-...-nodepeg-usd-report.npz  without them: for the peg-unaware policy (case 1), like its real-data tape

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/make_nodepeg_tapes.py
"""
import hashlib
import io
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / "curve-fx-sim/curve-fx-optimization/data/market"
SRC = MARKET / "binance/spot/blocks-20250324-d25-20261109/eth-d22-blocks-20250324-20261109.npz"
CRVUSD = MARKET / "primitives-d25-20250324-20261109/crvusd.npz"
OUT = ROOT / "study/inputs"
ORACLE = ("oracle_live", "oracle_cached", "oracle_cached_ts", "oracle_rule")


def write(path: Path, arrays: dict) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as archive:
        for name, array in arrays.items():
            buffer = io.BytesIO()
            np.lib.format.write_array(buffer, np.asanyarray(array), allow_pickle=False)
            archive.writestr(zipfile.ZipInfo(f"{name}.npy", (1980, 1, 1, 0, 0, 0)), buffer.getvalue())
    with np.load(path) as z:
        for k, v in arrays.items():
            assert np.array_equal(z[k], v), k
    print(f"wrote {path.relative_to(ROOT)}  {path.stat().st_size} bytes  sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


def main() -> None:
    with np.load(SRC) as z:
        tape = {k: z[k] for k in z.files}
    with np.load(CRVUSD) as z:
        q = z["q"].astype(float)
    rebuilt = tape["price"][:, 1] / q
    assert np.array_equal(rebuilt, tape["arb_price"]), "arb_price is not price[:, 1] / q"
    depeg_bp = (q - 1) * 1e4
    print(f"real tape: crvUSD depeg mean {depeg_bp.mean():+.2f} bp, min {depeg_bp.min():+.1f} bp, max {depeg_bp.max():+.1f} bp")
    flat = dict(tape)
    flat["arb_price"] = tape["price"][:, 1].copy()
    flat["oracle_live"] = np.ones_like(tape["oracle_live"])
    flat["oracle_cached"] = np.ones_like(tape["oracle_cached"])
    # oracle_cached_ts and oracle_rule unchanged: every read returns 1 whichever value the cache rule picks
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "eth-d22-blocks-20250324-20261109-nodepeg.npz", flat)
    write(OUT / "eth-d22-blocks-20250324-20261109-nodepeg-usd-report.npz",
          {k: v for k, v in flat.items() if k not in ORACLE})
    moved = np.abs(flat["arb_price"] / tape["arb_price"] - 1) * 1e4
    print(f"arb_price change vs real: mean {moved.mean():.2f} bp, p99 {np.percentile(moved, 99):.1f} bp, max {moved.max():.1f} bp")


if __name__ == "__main__":
    main()
