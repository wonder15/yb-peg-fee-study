"""Episode A/B: does the depeg itself change volume, rebalancing and YB growth? (thesis crux test)

The whole-window counterfactual (crvUSD at $1 for 19 months) diverges onto a different path: after months of
different trades the two pools sit in different states, and the comparison measures that drift, not the depeg.
Here both arms share the real tape up to T0 and so are bit-identical until then (the runs are deterministic).
From T0 on, arm B sees crvUSD at $1 (tools/make_nodepeg_tapes.py), arm A the real crvUSD. Over [T0, T0 + W] the
difference is the depeg's causal effect for that state and that market path. Placebo windows (crvUSD near $1) give
the path-noise floor of the same measurement.

usage (from curve-fx-optimization):  uv run --no-sync python ../../tools/episode_ab.py
outputs: study/runs/ep_*/ (series only), study/runs/episode_ab.txt; hybrid tapes and raw traces deleted after use
"""
import io
import json
import subprocess
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / "curve-fx-sim/curve-fx-optimization/data/market"
REAL = {"case2": MARKET / "binance/spot/blocks-20250324-d25-20261109/eth-d22-blocks-20250324-20261109.npz",
        "case1": ROOT / "study/inputs/eth-d22-blocks-20250324-20261109-usd-report.npz"}
FLAT = {"case2": ROOT / "study/inputs/eth-d22-blocks-20250324-20261109-nodepeg.npz",
        "case1": ROOT / "study/inputs/eth-d22-blocks-20250324-20261109-nodepeg-usd-report.npz"}
BASE_CFG = {"case2": ROOT / "study/configs/case2_repro.toml", "case1": ROOT / "study/configs/case1_first_propamm.toml"}
REAL_RUN = {"case2": ROOT / "study/runs/case2_repro", "case1": ROOT / "study/runs/case1_first_propamm"}
CRVUSD = MARKET / "primitives-d25-20250324-20261109/crvusd.npz"
WINDOW_DAYS = 30
# (label, T0 UTC, kind): chosen from the monthly depeg table (study/runs/crvusd_depeg.txt) before any result was seen
EPISODES = [
    ("2026-01-25 Feb-2026 depeg", "2026-01-25", "depeg"),
    ("2026-06-01 Jun-2026 depeg", "2026-06-01", "depeg"),
    ("2026-10-01 Oct-2026 depeg", "2026-10-01", "depeg"),
    ("2025-06-01 placebo", "2025-06-01", "placebo"),
    ("2025-08-01 placebo", "2025-08-01", "placebo"),
]
TRACE_INTERVAL = 25  # same as the full-window replays, so pre-T0 rows align one to one
SWITCH = ("arb_price", "oracle_live", "oracle_cached")
SERIES_KEYS = ("t", "n_trades", "n_rebalances", "yb_growth", "yb_growth_par", "price_scale", "p_cex", "fee")


def ts(day: str) -> int:
    return int(np.datetime64(day + "T00:00:00", "s").astype(int))


def hybrid(case: str, t0: int, out: Path) -> None:
    """The real tape with the crvUSD-dependent arrays replaced by the $1 counterfactual from slot T0 on."""
    with np.load(REAL[case]) as z:
        real = {k: z[k] for k in z.files}
    with np.load(FLAT[case]) as z:
        flat = {k: z[k] for k in z.files}
    start = float(np.asarray(real["t0"]).ravel()[0])
    step = float(np.asarray(real["block_s"]).ravel()[0])
    k0 = int(np.ceil((t0 - start) / step))
    arrays = dict(real)
    for name in SWITCH:
        if name in real:
            a = real[name].copy()
            a[k0:] = flat[name][k0:]
            arrays[name] = a
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as archive:
        for name, array in arrays.items():
            buf = io.BytesIO()
            np.lib.format.write_array(buf, np.asanyarray(array), allow_pickle=False)
            archive.writestr(zipfile.ZipInfo(f"{name}.npy", (1980, 1, 1, 0, 0, 0)), buf.getvalue())


def config(case: str, name: str, tape: Path) -> Path:
    """The case's config with only the run id and the block tape replaced."""
    lines = BASE_CFG[case].read_text().splitlines()
    section, out = "", []
    for line in lines:
        if line.startswith("["):
            section = line.strip()
        if section == "[run]" and line.startswith("id = "):
            line = f'id = "{name}"'
        if line.startswith("block_tape = "):
            line = f'block_tape = "../inputs/ep/{tape.name}"'
        out.append(line)
    path = ROOT / "study/configs" / f"{name}.toml"  # beside the base configs: their relative paths stay valid
    path.write_text("\n".join(out) + "\n")
    return path



def series(run: Path) -> dict[str, np.ndarray]:
    cache = run / "trace" / "buckets.npz"
    if cache.exists():
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    trace = sorted((run / "trace").glob("*.trace.json"))[0]
    rows = json.loads(trace.read_text())
    s = {k: np.array([float(r[k]) for r in rows]) for k in SERIES_KEYS}
    np.savez(cache, **s)
    return s


def window(s: dict[str, np.ndarray], t0: int, t1: int) -> dict[str, float]:
    i0 = int(np.searchsorted(s["t"], t0, side="right")) - 1
    i1 = int(np.searchsorted(s["t"], t1, side="right")) - 1
    m = (s["t"] >= t0) & (s["t"] <= t1)
    gap = np.abs(s["price_scale"][m] / s["p_cex"][m] - 1)
    years = (s["t"][i1] - s["t"][i0]) / (365 * 86400)
    ann = lambda g: 100 * (g ** (1 / years) - 1)  # noqa: E731
    return {"trades": s["n_trades"][i1] - s["n_trades"][i0], "rebal": s["n_rebalances"][i1] - s["n_rebalances"][i0],
            "gap": 100 * gap.mean(), "yb": ann(s["yb_growth"][i1] / s["yb_growth"][i0]),
            "yb_par": ann(s["yb_growth_par"][i1] / s["yb_growth_par"][i0])}


EXCLUDED = [(1793304000, 1793347200)]  # same as the configs' session.excluded_time_ranges (Binance-hack anomaly)


def depeg(t0: int, t1: int) -> tuple[float, float]:
    """crvUSD depeg mean / min (bp) over [t0, t1), skipping the excluded ranges as the simulation does."""
    with np.load(CRVUSD) as z:
        q, start = z["q"].astype(float), float(z["t0"])
    i0, i1 = int((t0 - start) / 12), int((t1 - start) / 12)
    t = start + 12 * np.arange(i0, i1)
    keep = np.ones(len(t), bool)
    for lo, hi in EXCLUDED:
        keep &= ~((t >= lo) & (t < hi))
    d = (q[i0:i1][keep] - 1) * 1e4
    return float(d.mean()), float(d.min())


def main() -> None:
    (ROOT / "study/inputs/ep").mkdir(parents=True, exist_ok=True)
    lines = [f"Episode A/B, {WINDOW_DAYS}-day windows. A = real crvUSD; B = crvUSD held at $1 from T0 "
             "(both arms identical before T0).",
             "trades = arbitrage trades; rebal = price_scale moves; gap = mean |price_scale/CEX - 1| %; "
             "YB = annualised YB growth % (par = book at crvUSD $1).", ""]
    for case in ("case1", "case2"):
        lines.append(f"== {case} ({'1508, peg-unaware fees' if case == 'case1' else '1525, peg-aware fees'})")
        lines.append(f"{'episode':27s} {'depeg mean/min bp':>17s} | {'trades A':>8s} {'B':>6s} {'A/B':>5s} | "
                     f"{'rebal A':>7s} {'B':>5s} | {'gap A':>5s} {'B':>5s} | {'YB A':>6s} {'B':>6s} {'A-B':>6s} | "
                     f"{'par A-B':>7s} | pre-T0 same")
        for label, day, _kind in EPISODES:
            t0 = ts(day)
            t1 = t0 + WINDOW_DAYS * 86400
            name = f"ep_{case}_{day}"
            tape = ROOT / "study/inputs/ep" / f"{name}.npz"
            run = ROOT / "study/runs" / name
            if not (run / "trace" / "buckets.npz").exists():
                hybrid(case, t0, tape)
                cfg = config(case, name, tape)
                subprocess.run([str(ROOT / "tools/run_case.sh"), str(cfg)], check=True)
                subprocess.run([str(ROOT / "tools/replay_case.sh"), str(run), str(TRACE_INTERVAL)], check=True)
                series(run)
                for f in (run / "trace").glob("*.trace.json"):
                    f.unlink()
                tape.unlink()
            a, b = series(REAL_RUN[case]), series(run)
            pre = a["t"] < t0 - 3600
            same = bool(np.array_equal(a["price_scale"][pre], b["price_scale"][pre])
                        and np.array_equal(a["n_trades"][pre], b["n_trades"][pre]))
            wa, wb = window(a, t0, t1), window(b, t0, t1)
            dm, dmin = depeg(t0, t1)
            lines.append(f"{label:27s} {dm:+8.1f} {dmin:+8.1f} | {wa['trades']:8.0f} {wb['trades']:6.0f} "
                         f"{wa['trades'] / wb['trades']:5.2f} | {wa['rebal']:7.0f} {wb['rebal']:5.0f} | "
                         f"{wa['gap']:5.2f} {wb['gap']:5.2f} | {wa['yb']:6.2f} {wb['yb']:6.2f} "
                         f"{wa['yb'] - wb['yb']:+6.2f} | {wa['yb_par'] - wb['yb_par']:+7.2f} | {same}")
            print(lines[-1], flush=True)
        lines.append("")
    (ROOT / "study/runs/episode_ab.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
