"""Case-1 input: the WETH finalist block tape without its crvUSD rate oracle.

The vote-1508 policy (0xAEa95d55...) prices fees off the Pyth USD report directly (no BANK / aggregator constructor
argument), while vote 1525's divides by the market's crvUSD rate. The harness applies a rate oracle exactly when the
tape carries the four oracle_* arrays (event_loop.hpp, `oracle_on`), so case 1 reads the same tape with only those
arrays removed. price, arb_price (the crvUSD price the arbitrageur and the LevAMM trade at) and every other array are
byte-identical. With no tape oracle, the YB book's LP oracle uses the aggregator at par (1.0).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/make_usd_report_tape.py
"""
import hashlib
import io
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/eth-d22-blocks-20250324-20261109.npz"
DST = ROOT / "study/inputs/eth-d22-blocks-20250324-20261109-usd-report.npz"
DROP = {"oracle_live", "oracle_cached", "oracle_cached_ts", "oracle_rule"}


def main() -> None:
    with np.load(SRC) as z:
        arrays = {k: z[k] for k in z.files}
    missing = DROP - arrays.keys()
    if missing:
        raise SystemExit(f"source tape lacks {sorted(missing)}")
    kept = {k: v for k, v in arrays.items() if k not in DROP}
    DST.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DST, "w", zipfile.ZIP_STORED) as archive:
        for name, array in kept.items():
            buffer = io.BytesIO()
            np.lib.format.write_array(buffer, np.asanyarray(array), allow_pickle=False)
            archive.writestr(zipfile.ZipInfo(f"{name}.npy", (1980, 1, 1, 0, 0, 0)), buffer.getvalue())
    with np.load(DST) as z:
        for k in kept:
            assert np.array_equal(z[k], kept[k]), k
    digest = hashlib.sha256(DST.read_bytes()).hexdigest()
    print("kept:", sorted(kept))
    print("dropped:", sorted(DROP))
    print(f"wrote {DST.relative_to(ROOT)}  {DST.stat().st_size} bytes  sha256 {digest}")


if __name__ == "__main__":
    main()
