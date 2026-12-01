"""Overlay every study case on one shared timeline from their full-trace replays (fxopt shiftclick traces).

Panels (all cases, same x axis):
  1. ETH price (CEX) and each case's price_scale
  2. YB deposit growth (LT value in ETH terms, yb_growth): the headline series
  3. Rolling 30-day annualised YB APY from yb_growth
  4. LP net growth (xcp series: virtual price x supply, net of donation burns)
  5. |price_scale / CEX - 1|: how far the pool's liquidity centre trails the market
  6. Pool fee quoted at each trace row (6 h median)
  7. Cumulative arbitrage trades and LevAMM releverage trades

usage (from curve-fx-optimization):
  uv run --no-sync python ../../tools/plot_cases.py OUT.png LABEL=RUN_DIR [LABEL=RUN_DIR ...]
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

FIELDS = ("t", "p_cex", "price_scale", "yb_growth", "yb_growth_par", "xcp", "vp", "total_supply", "fee",
          "n_trades", "yb_releverage_trades")
COLORS = ["#7f7f7f", "#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#8c564b"]
DAY = 86400.0


def load_trace(run: Path) -> dict[str, np.ndarray]:
    traces = sorted((run / "trace").glob("*.trace.json"))
    if not traces:
        raise SystemExit(f"{run}: no trace; run tools/replay_case.sh {run} first")
    cache = run / "trace" / "series.npz"
    if cache.exists() and cache.stat().st_mtime > traces[0].stat().st_mtime:
        with np.load(cache) as z:
            return {k: z[k] for k in z.files}
    rows = json.loads(traces[0].read_text())
    series = {k: np.array([float(r.get(k) if r.get(k) is not None else np.nan) for r in rows]) for k in FIELDS}
    np.savez(cache, **series)
    return series


def rolling_apy(t: np.ndarray, g: np.ndarray, window_days: float) -> np.ndarray:
    """Annualised growth over the trailing window, (g_t / g_{t-w})^(365/w) - 1, NaN before a full window."""
    j = np.searchsorted(t, t - window_days * DAY)
    out = np.full_like(g, np.nan)
    ok = (t - t[0]) >= window_days * DAY
    ratio = g[ok] / g[j[ok]]
    out[ok] = np.where(ratio > 0, ratio ** (365.0 / window_days) - 1.0, np.nan)
    return out


def median_6h(t: np.ndarray, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    bins = np.floor((t - t[0]) / (6 * 3600)).astype(int)
    edges = np.flatnonzero(np.diff(bins)) + 1
    groups = np.split(x, edges)
    times = np.split(t, edges)
    return np.array([g[0] for g in times]), np.array([np.nanmedian(g) for g in groups])


def dates(t: np.ndarray):
    return t.astype("datetime64[s]").astype(object)


def main(out: str, specs: list[str]) -> None:
    cases = []
    for spec in specs:
        label, path = spec.split("=", 1)
        cases.append((label, load_trace(Path(path))))
    fig, ax = plt.subplots(7, 1, figsize=(15, 26), sharex=True,
                           gridspec_kw={"height_ratios": [1.3, 1.3, 1.1, 1.1, 0.9, 0.8, 0.8]})
    base = cases[0][1]
    ax[0].plot(dates(base["t"]), base["p_cex"], color="black", lw=0.8, label="ETH (CEX)")
    for i, (label, s) in enumerate(cases):
        c = COLORS[i % len(COLORS)]
        d = dates(s["t"])
        ax[0].plot(d, s["price_scale"], color=c, lw=0.7, alpha=0.85, label=f"{label}: price_scale")
        g = s["yb_growth"]
        ax[1].plot(d, (g - 1) * 100, color=c, lw=1.2,
                   label=f"{label}: final {100 * (g[-1] - 1):+.2f}%")
        ax[2].plot(d, 100 * rolling_apy(s["t"], g, 30), color=c, lw=0.8, alpha=0.9, label=label)
        lp = s["xcp"] if np.isfinite(s["xcp"]).all() else s["vp"]
        ax[3].plot(d, (lp / lp[0] - 1) * 100, color=c, lw=1.1, label=f"{label}: final {100 * (lp[-1] / lp[0] - 1):+.2f}%")
        gap = np.abs(s["price_scale"] / s["p_cex"] - 1) * 100
        tt, gm = median_6h(s["t"], gap)
        ax[4].plot(dates(tt), gm, color=c, lw=0.8, alpha=0.85, label=f"{label}: mean {np.nanmean(gap):.2f}%")
        tt, fm = median_6h(s["t"], s["fee"] * 100)
        ax[5].plot(dates(tt), fm, color=c, lw=0.8, alpha=0.85, label=label)
        ax[6].plot(d, s["n_trades"], color=c, lw=1.1, label=f"{label}: arb trades {int(s['n_trades'][-1])}")
        ax[6].plot(d, s["yb_releverage_trades"], color=c, lw=1.1, ls="--",
                   label=f"{label}: releverage {int(s['yb_releverage_trades'][-1])}")
    titles = ["ETH price and each pool's price_scale (liquidity centre)",
              "YB deposit growth: LT value in ETH terms (%), the headline series",
              "Rolling 30-day annualised YB APY (%)",
              "LP net growth (%): virtual price x supply, net of donation burns",
              "|price_scale / CEX - 1| (%), 6 h median: how far liquidity trails the market",
              "Fee quoted for a small swap at each trace sample (%), 6 h median. Policy cases show their fallback fee "
              "here: a sample carries no fresh report, and the discounted corrective-swap fee applies only to trades "
              "that bring one",
              "Cumulative trades: arbitrage (solid) and LevAMM releverage (dashed)"]
    for a, title in zip(ax, titles):
        a.set_title(title, fontsize=11)
        a.grid(alpha=0.3)
        a.legend(fontsize=8, loc="upper left", ncol=2 if len(cases) > 3 else 1)
    ax[2].axhline(0, color="black", lw=0.6)
    ax[2].set_ylim(-30, 60)
    ax[6].xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax[6].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.suptitle("yb-WETH/crvUSD: study cases on the same inputs, 2025-03-24 .. 2026-11-09", fontsize=14, y=0.995)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
