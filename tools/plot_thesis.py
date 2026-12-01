"""The thesis test in one figure: does a crvUSD depeg cut the pool's trading, and does peg-aware pricing fix it?

Panels:
  1. crvUSD depeg (bp) over the whole window, the three depeg test windows and two placebo windows shaded.
  2. Feb 2026 episode, cumulative arbitrage trades, real crvUSD vs crvUSD held at $1: case 1 (left), case 2 (right).
  3. Feb 2026 episode, YB growth rebased at T0, same layout (case 2 also at crvUSD par).
  4. All episodes: trades ratio real / $1 per case, placebo range shaded.
  5. All episodes: YB APY difference real − $1 (pt/yr).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/plot_thesis.py [OUT.png]
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from episode_ab import CRVUSD, EPISODES, EXCLUDED, REAL_RUN, WINDOW_DAYS, series, ts, window  # noqa: E402

RUNS = ROOT / "study/runs"
C1, C2 = "#1f77b4", "#d62728"
CASES = [("case1", C1, "Case 1: first propAMM (vote 1508), fees assume crvUSD = $1"),
         ("case2", C2, "Case 2: current (vote 1525), fees read the real crvUSD price")]


def dates(t):
    return np.asarray(t).astype("datetime64[s]").astype(object)


def crvusd_hourly():
    with np.load(CRVUSD) as z:
        q, start = z["q"].astype(float), float(z["t0"])
    t = start + 12 * np.arange(len(q))
    keep = np.ones(len(t), bool)
    for lo, hi in EXCLUDED:
        keep &= ~((t >= lo) & (t < hi))
    h = ((t - t[0]) // 3600).astype(int)
    d = np.where(keep, (q - 1) * 1e4, np.nan)
    n = h.max() + 1
    s = np.bincount(h, np.nan_to_num(d), n)
    c = np.bincount(h, np.isfinite(d).astype(float), n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return t[0] + 3600 * np.arange(n), s / c


def rebased(s, key, t0, t1):
    k = (s["t"] >= t0) & (s["t"] <= t1)
    i0 = int(np.searchsorted(s["t"], t0, side="right")) - 1
    return dates(s["t"][k]), s[key][k], s[key][i0]


def panel_depeg(ax, th, dh):
    ax.plot(dates(th), dh, color="black", lw=0.6)
    ax.axhline(0, color="grey", lw=0.6)
    for _label, day, kind in EPISODES:
        t0 = ts(day)
        ax.axvspan(dates([t0])[0], dates([t0 + WINDOW_DAYS * 86400])[0],
                   color="orange" if kind == "depeg" else "green", alpha=0.2)
        ax.text(dates([t0])[0], 8, ("depeg " if kind == "depeg" else "placebo ") + day[:7], fontsize=8)
    ax.set_ylim(-150, 20)
    ax.set_title("crvUSD depeg (bp, hourly mean; Binance-hack hours excluded). Orange = depeg test windows, "
                 "green = placebo windows (crvUSD ≈ $1)", fontsize=11)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax.grid(alpha=0.3)


def panel_feb(fig, gs, th, dh):
    t0 = ts("2026-01-25")
    t1 = t0 + WINDOW_DAYS * 86400
    m = (th >= t0) & (th <= t1)
    for col, (case, colour, title) in enumerate(CASES):
        a, b = series(REAL_RUN[case]), series(RUNS / f"ep_{case}_2026-01-25")
        ax = fig.add_subplot(gs[1, col])
        for s, ls, lab in ((a, "-", "real crvUSD"), (b, "--", "same run, crvUSD held at $1")):
            d, v, v0 = rebased(s, "n_trades", t0, t1)
            ax.plot(d, v - v0, color=colour, ls=ls, lw=1.6, label=f"{lab}: {v[-1] - v0:.0f} trades")
        ax.set_title(f"{title}\nFeb 2026 depeg: cumulative arbitrage trades from 25 Jan", fontsize=10)
        ax.legend(fontsize=8, loc="upper left")
        ax.grid(alpha=0.3)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
        axr = ax.twinx()
        axr.fill_between(dates(th[m]), np.nan_to_num(dh[m]), 0, color="black", alpha=0.12)
        axr.set_ylim(-400, 40)
        axr.set_ylabel("crvUSD depeg bp (grey fill)", fontsize=8)
        ax2 = fig.add_subplot(gs[2, col])
        for s, ls, lab in ((a, "-", "real crvUSD"), (b, "--", "crvUSD held at $1")):
            d, v, v0 = rebased(s, "yb_growth", t0, t1)
            ax2.plot(d, 100 * (v / v0 - 1), color=colour, ls=ls, lw=1.6, label=f"YB value, {lab}")
            if case == "case2":
                d, v, v0 = rebased(s, "yb_growth_par", t0, t1)
                ax2.plot(d, 100 * (v / v0 - 1), color="grey", ls=ls, lw=1.0, label=f"YB value at crvUSD par, {lab}")
        ax2.set_title("Feb 2026 depeg: YB deposit growth from 25 Jan (%)", fontsize=10)
        ax2.legend(fontsize=8, loc="upper left")
        ax2.grid(alpha=0.3)
        ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))


def panel_summary(fig, gs):
    labels, ratio, dyb, dpar = [], {"case1": [], "case2": []}, {"case1": [], "case2": []}, []
    for _label, day, kind in EPISODES:
        t0 = ts(day)
        labels.append(("placebo " if kind == "placebo" else "depeg ") + day[:7])
        for case in ("case1", "case2"):
            wa = window(series(REAL_RUN[case]), t0, t0 + WINDOW_DAYS * 86400)
            wb = window(series(RUNS / f"ep_{case}_{day}"), t0, t0 + WINDOW_DAYS * 86400)
            ratio[case].append(wa["trades"] / wb["trades"])
            dyb[case].append(wa["yb"] - wb["yb"])
            if case == "case2":
                dpar.append(wa["yb_par"] - wb["yb_par"])
    x = np.arange(len(labels))
    pl = [i for i, (_, _, k) in enumerate(EPISODES) if k == "placebo"]
    ax = fig.add_subplot(gs[3, :])
    ax.bar(x - 0.2, ratio["case1"], 0.4, color=C1, label="case 1 (fees assume crvUSD = $1)")
    ax.bar(x + 0.2, ratio["case2"], 0.4, color=C2, label="case 2 (fees read the real crvUSD price)")
    lo = min(ratio[c][i] for c in ratio for i in pl)
    hi = max(ratio[c][i] for c in ratio for i in pl)
    ax.axhspan(lo, hi, facecolor="green", alpha=0.25, edgecolor="darkgreen", ls="--", zorder=3,
               label=f"placebo range {lo:.2f}–{hi:.2f} (what chance alone gives)")
    ax.axhline(1, color="black", lw=0.7)
    for i in x:
        ax.text(i - 0.2, ratio["case1"][i] + 0.01, f"{ratio['case1'][i]:.2f}", ha="center", fontsize=9)
        ax.text(i + 0.2, ratio["case2"][i] + 0.01, f"{ratio['case2'][i]:.2f}", ha="center", fontsize=9)
    ax.set_xticks(x, labels)
    ax.set_ylim(0.4, 1.15)
    ax.set_title("Trades with the real crvUSD ÷ trades with crvUSD held at $1, 30 days from each start date "
                 "(below 1 = the depeg cost the pool trades)", fontsize=10)
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.3, axis="y")
    ax = fig.add_subplot(gs[4, :])
    ax.bar(x - 0.27, dyb["case1"], 0.27, color=C1, label="case 1, YB value")
    ax.bar(x, dyb["case2"], 0.27, color=C2, label="case 2, YB value at market crvUSD")
    ax.bar(x + 0.27, dpar, 0.27, color="#f4a582", label="case 2, YB value at crvUSD par")
    for i in x:
        for off, v in ((-0.27, dyb["case1"][i]), (0, dyb["case2"][i]), (0.27, dpar[i])):
            ax.text(i + off, v + (0.2 if v >= 0 else -0.6), f"{v:+.1f}", ha="center", fontsize=8)
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(x, labels)
    ax.set_title("YB APY with the real crvUSD minus YB APY with crvUSD held at $1, 30-day windows (points per year; "
                 "below 0 = the depeg cost YB)", fontsize=10)
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.3, axis="y")


def main(out: str) -> None:
    th, dh = crvusd_hourly()
    fig = plt.figure(figsize=(15, 22))
    gs = fig.add_gridspec(5, 2, height_ratios=[1.0, 1.1, 1.1, 1.0, 1.0])
    panel_depeg(fig.add_subplot(gs[0, :]), th, dh)
    panel_feb(fig, gs, th, dh)
    panel_summary(fig, gs)
    fig.suptitle("Thesis test: does a crvUSD depeg cut the pool's trading, and does peg-aware pricing fix it?",
                 fontsize=14, y=0.995)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "study/figures/thesis_depeg_test.png"))

