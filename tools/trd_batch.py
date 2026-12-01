"""Hourly TRD for every candidate of a stored grid run: replay each with a full trace (fxopt's trace_stored_candidate,
the same call as `fxopt shiftclick`, trace interval 300 events = one row per hour), compute TRD per row with
tools/trd.py, keep a compact series, delete the trace. Bit-identity of the replay with the stored run is asserted on
yb_apy, trades and max_7d_rel_price_diff.

Output per run: study/runs/<run>/trd.npz with, per ordinal (row-aligned with the run's results):
  t[n_rows], trd[n_ord, n_rows] (signed TRD, fraction), gap (price_scale / CEX - 1), yb_growth, fee (pool fee at the
  sampled state), eth_share; and per ordinal yb_apy, trades, and the summaries trd_mean_bp, trd_p99_bp, trd_max_bp,
  hours_over_100bp (discount = max(0, -TRD)).

Liquidity fee rate in the TRD (the pool's _fee for a liquidity operation): fallback_fee for policy runs
(YBOraclizedPolicy returns it for every liquidity operation); the native mid/out/fee_gamma curve without a policy.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/trd_batch.py RUN [RUN ...] [--workers 8]
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import orjson

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from trd import trd_from_trace  # noqa: E402

INTERVAL = 300  # trace rows every 300 events: the event grid is 12 s blocks, so one row per hour
KEYS = ("t", "token0", "token1", "price_scale", "D", "total_supply", "vp", "yb_collateral_lp", "yb_debt", "p_cex",
        "yb_growth", "fee", "xp_0", "xp_1")
TMP = ROOT / ".tools/tmp/trd_batch"
TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
_AGG: dict[str, np.ndarray | int] = {}


def tape_agg(t: np.ndarray) -> np.ndarray:
    """The YieldBasis crvUSD aggregator (tape oracle_live) at each time: what LT reads in every case. Case 2/3 traces
    carry exactly this value (checked: max difference 0); case 1's harness book used 1 (its tape has no rate oracle)."""
    if not _AGG:
        with np.load(TAPE) as z:
            _AGG.update(live=z["oracle_live"].astype(float), t0=int(z["t0"]), step=int(z["block_s"]))
    live = _AGG["live"]
    i = np.clip(((t - _AGG["t0"]) // _AGG["step"]).astype(int), 0, len(live) - 1)
    return live[i]


def _pool_fee_args(run: Path, ordinal: int) -> tuple[float, dict]:
    from fxopt.results import read_result_columns  # noqa: PLC0415
    r = read_result_columns(run, metrics=())
    c = r.grid.candidate_at(ordinal).payload
    amp = 50000.0  # pool.A of the yb-WETH template (A = 5 x A_MULTIPLIER)
    pp = c.get("policy_params")
    if pp:
        return amp, {"liq_fee": float(pp[2])}  # fallback_fee
    return amp, {"native": (0.0136, 0.0282, 0.0049619476)}  # template mid_fee, out_fee, fee_gamma


def one(run: str, ordinal: int) -> dict:
    from fxopt.results import read_result_columns  # noqa: PLC0415
    from fxopt.shiftclick import trace_stored_candidate  # noqa: PLC0415
    runp = Path(run)
    cols = read_result_columns(runp, metrics=("yb_apy", "trades", "max_7d_rel_price_diff"))
    out = Path(tempfile.mkdtemp(prefix=f"{runp.name}-{ordinal}-", dir=TMP))
    try:
        summary = trace_stored_candidate(cols.run_id, cols.metadata, candidate=cols.candidate_at(ordinal),
                                         ordinal=ordinal, output_dir=out, trace_interval=INTERVAL)
        res = orjson.loads(summary.read_bytes())["result"]
        m = res["metrics"]
        for k in ("yb_apy", "trades", "max_7d_rel_price_diff"):
            stored = float(cols.metrics[k][ordinal])
            if not (stored == float(m[k])):
                raise RuntimeError(f"{run} #{ordinal}: replay {k} {m[k]} != stored {stored}")
        rows = orjson.loads(Path(res["artifacts"]["trace_path"]).read_bytes())
    finally:
        shutil.rmtree(out, ignore_errors=True)
    s = {k: np.array([float(r[k]) for r in rows]) for k in KEYS}
    amp, fee = _pool_fee_args(runp, ordinal)
    agg = tape_agg(s["t"])
    t = trd_from_trace(s, amp, agg=agg, **fee)
    t_par = trd_from_trace(s, amp, agg=1.0, **fee)
    return {"ordinal": ordinal, "t": s["t"], "trd": t, "trd_par": t_par, "agg": agg,
            "gap": s["price_scale"] / s["p_cex"] - 1,
            "yb_growth": s["yb_growth"], "fee": s["fee"], "eth_share": s["xp_1"] / (s["xp_0"] + s["xp_1"]),
            "yb_apy": float(m["yb_apy"]), "trades": float(m["trades"])}


def batch(run: Path, workers: int) -> Path:
    from fxopt.results import read_result_columns  # noqa: PLC0415
    n = read_result_columns(run, metrics=()).row_count
    dest = run / "trd.npz"
    if dest.exists():
        with np.load(dest) as z:
            if int(z["trd"].shape[0]) == n:
                print(f"{run.name}: trd.npz present ({n} ordinals)", flush=True)
                return dest
    TMP.mkdir(parents=True, exist_ok=True)
    got: dict[int, dict] = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, str(run), o) for o in range(n)]
        for f in as_completed(futs):
            r = f.result()
            got[r["ordinal"]] = r
            if len(got) % 20 == 0 or len(got) == n:
                print(f"{run.name}: {len(got)}/{n}", flush=True)
    rows = min(len(got[o]["t"]) for o in range(n))
    stack = lambda k: np.vstack([got[o][k][:rows] for o in range(n)])  # noqa: E731
    trd = stack("trd")
    disc = 1e4 * np.maximum(0.0, -trd)
    disc_par = 1e4 * np.maximum(0.0, -stack("trd_par"))
    np.savez_compressed(dest, t=got[0]["t"][:rows], trd=trd.astype(np.float32),
                        trd_par=stack("trd_par").astype(np.float32), agg=got[0]["agg"][:rows],
                        trd_par_mean_bp=disc_par.mean(axis=1), trd_par_p99_bp=np.quantile(disc_par, 0.99, axis=1),
                        gap=stack("gap").astype(np.float32),
                        yb_growth=stack("yb_growth"), fee=stack("fee").astype(np.float32),
                        eth_share=stack("eth_share").astype(np.float32),
                        yb_apy=np.array([got[o]["yb_apy"] for o in range(n)]),
                        trades=np.array([got[o]["trades"] for o in range(n)]),
                        trd_mean_bp=disc.mean(axis=1), trd_p99_bp=np.quantile(disc, 0.99, axis=1),
                        trd_max_bp=disc.max(axis=1), hours_over_100bp=(disc > 100).sum(axis=1))
    return dest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    for r in a.runs:
        p = Path(r)
        if not p.is_absolute():
            p = ROOT / "study/runs" / r
        print(f"{p.name}: wrote {batch(p, a.workers)}", flush=True)


if __name__ == "__main__":
    main()
