"""Case 3J figure 2: case 1, case 2 and the joint optimum J over the same window, 2025-03-24 -> 2026-11-09.

All three arms run on the same 20 validation path variants (hurdles never used to choose J), gas 0.3 crvUSD/swap.
Lines = mean over the 20 paths; bands = 10th..90th percentile across paths.
  1. ETH price (context) and crvUSD depeg (aggregator - 1, bp), shaded where crvUSD < -10 bp
  2. YB growth: LT value per deposit in ETH (1 = break-even vs holding ETH)
  3. J minus case 2 and J minus case 1, cumulative YB growth in pt (where the gap is earned)
  4. TRD discount (7-day rolling mean of max(0, -TRD), bp): what a withdrawal would have lost at that time
  5. price_scale gap to the market (7-day rolling max of |price_scale / CEX - 1|)

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/plot_case3j_timeseries.py [OUT.png]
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
from case3j_report import arms, series  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "study/figures/case3j_timeseries.png"
TAPE = ROOT / "curve-fx-sim/curve-fx-optimization/data/market/binance/spot/blocks-20250324-d25-20261109/" \
              "eth-d22-blocks-20250324-20261109.npz"
STYLE = {"case 1": ("#7f7f7f", "case 1: vote 1508 + YB prop 60"),
         "case 2": ("#1f77b4", "case 2: vote 1525 (live today)"),
         "J": ("#e6550d", "3J-J: joint optimum at case 2's TRD (0.60% k−1 fl 0.50%)"),
         "M": ("#2ca02c", "3J-M: frontier knee, +23 bp TRD budget (0.575% k−4 fl 0.50%; post hoc)")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#999999",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold",
                     "axes.titlesize": 10, "axes.titlelocation": "left"})


def rolling(x: np.ndarray, n: int, fn) -> np.ndarray:
    """Trailing n-row window along the last axis (NaN until full)."""
    out = np.full(x.shape, np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw  # noqa: PLC0415
    out[..., n - 1:] = fn(sw(x, n, axis=-1), axis=-1)
    return out


def band(ax, d, y, colour, label, lw=1.6):
    ax.fill_between(d, np.nanpercentile(y, 10, axis=0), np.nanpercentile(y, 90, axis=0), color=colour, alpha=0.18,
                    lw=0)
    ax.plot(d, np.nanmean(y, axis=0), color=colour, lw=lw, label=label)


def shade_depeg(ax, d, dep):
    on = dep > 10
    ax.fill_between(d, 0, 1, where=on, transform=ax.get_xaxis_transform(), color="#9e9ac8", alpha=0.16, lw=0)


def main() -> None:
    A = {k: v for k, v in arms().items() if k in STYLE}
    S = {lab: series(run, idx) for lab, (run, _, idx) in A.items()}
    n = min(len(s["t"]) for s in S.values())
    t = S["case 2"]["t"][:n]
    d = t.astype("datetime64[s]").astype("datetime64[ms]").astype(object)
    dep = 1e4 * (1 - S["case 2"]["agg"][:n])
    with np.load(TAPE) as z:
        t0, step, px = int(z["t0"]), int(z["block_s"]), z["price"][:, 0]
    eth = px[np.clip(((t - t0) // step).astype(int), 0, len(px) - 1)]
    W = 24 * 7
    fig, axs = plt.subplots(5, 1, figsize=(15, 15.5), sharex=True, facecolor="white",
                            gridspec_kw={"height_ratios": [1.0, 1.7, 1.15, 1.15, 0.95], "hspace": 0.16})
    ax = axs[0]
    ax.plot(d, eth, color="#444444", lw=1)
    ax.set_ylabel("ETH  $")
    ax2 = ax.twinx()
    ax2.fill_between(d, 0, -dep, color="#756bb1", alpha=0.55, lw=0)
    ax2.set_ylabel("crvUSD − $1  (bp)", color="#756bb1")
    ax2.spines["right"].set_visible(True)
    ax2.set_ylim(min(-60, -np.nanmax(dep) * 1.05), 60)
    ax.set_title("Market: ETH price and the crvUSD depeg that actually occurred (purple; shaded below in every "
                 "panel where crvUSD < −10 bp)")
    ax = axs[1]
    for lab, s in S.items():
        band(ax, d, s["yb_growth"][:, :n], STYLE[lab][0], STYLE[lab][1] +
             f"   (YB APY {100 * A[lab][1]['yb_apy'].mean():.2f}%)", lw=2)
    ax.axhline(1, color="#999999", lw=0.8)
    ax.set_ylabel("YB growth  (LT value / deposit, in ETH)")
    ax.set_title("YB position: growth over holding ETH (line = mean of 20 path variants; band = 10th–90th percentile)")
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    ax = axs[2]
    g2 = S["case 2"]["yb_growth"][:, :n]
    for arm, ref, colour, ls in (("M", "case 2", "#2ca02c", "-"), ("J", "case 2", "#e6550d", "-"),
                                 ("case 2", "case 1", "#1f77b4", "--")):
        diff = 100 * (S[arm]["yb_growth"][:, :n] - S[ref]["yb_growth"][:, :n])
        band(ax, d, diff, colour, f"{arm} − {ref}")
        ax.lines[-1].set_linestyle(ls)
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_ylabel("cumulative YB gap  (pt)")
    ax.set_title("Where the difference is earned: cumulative YB growth gap, paired by path variant "
                 "(band = 10th–90th percentile)")
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    ax = axs[3]
    for lab, s in S.items():
        disc = 1e4 * np.maximum(0.0, -s["trd"][:, :n].astype(float))
        band(ax, d, rolling(disc, W, np.mean), STYLE[lab][0],
             f"{STYLE[lab][1]}   (mean {A[lab][1]['trd_mean_bp'].mean():.0f} bp)")
    ax.set_ylabel("TRD discount  (bp, 7-day mean)")
    ax.set_title("Temporary Redemption Discount: what an exit at that time would have lost vs Fundamental Value")
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    ax = axs[4]
    for lab, s in S.items():
        band(ax, d, 100 * rolling(np.abs(s["gap"][:, :n].astype(float)), W, np.max), STYLE[lab][0], STYLE[lab][1])
    ax.set_ylabel("|price_scale / ETH − 1|  (%, 7-day max)")
    ax.set_title("How far the pool's price trails the market (the source of TRD)")
    for ax in axs:
        shade_depeg(ax, d, dep)
        ax.grid(alpha=0.22)
    axs[-1].xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 4, 7, 10)))
    axs[-1].xaxis.set_minor_locator(mdates.MonthLocator())
    axs[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.suptitle("Case 1 vs case 2 vs the joint-optimised case 3J (J and M) over the crvUSD path that occurred",
                 fontsize=14, fontweight="bold", x=0.06, ha="left", y=0.997)
    fig.text(0.06, 0.976, "yb-WETH/crvUSD simulation, 2025-03-24 → 2026-11-09, Binance-hack hours excluded. Same 20 "
             "path variants (validation hurdles) for every arm; gas 0.3 crvUSD per arbitrage swap.\n"
             "Case 1's harness values its YB book at crvUSD = $1 (its tape has no rate oracle); cases 2 and 3J at the "
             "crvUSD aggregator. At par, case 2 and 3J are ~0.55 pt/yr higher still.",
             fontsize=9.5, color="#444444", va="top")
    fig.subplots_adjust(left=0.06, right=0.94, top=0.935, bottom=0.03)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
