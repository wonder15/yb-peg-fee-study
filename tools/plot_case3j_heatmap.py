"""Case 3J figure 1: the joint search. YB APY and TRD over the fee-schedule plane, and the trade-off between them.

Row 1: YB APY (mean of 20 discovery paths) over base fee x depeg slope k, one panel per floor (none / 0.45% / 0.50%).
Row 2: mean TRD discount over the same plane. Cells no worse than case 2 on both TRD measures are outlined; case 2
(reference, dashed red) and the joint optimum J (gold star) are marked. Right: every cell in the (TRD, YB APY) plane
with the Pareto frontier; colour = floor, marker size = fewer stuck paths.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/plot_case3j_heatmap.py [OUT.png]
input: study/runs/c3j_cells.npz (tools/case3j_select.py)
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "study/figures/case3j_joint_search.png"
FLOORS = (0.0, 0.0045, 0.005)
FLOOR_LAB = {0.0: "no floor", 0.0045: "floor 0.45%", 0.005: "floor 0.50%"}
FLOOR_COL = {0.0: "#1f77b4", 0.0045: "#ff7f0e", 0.005: "#2ca02c"}
INK = "#222222"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#888888",
                     "axes.titleweight": "bold", "axes.titlesize": 10})


def norm_around(v: np.ndarray, centre: float) -> TwoSlopeNorm:
    lo, hi = float(np.nanmin(v)), float(np.nanmax(v))
    return TwoSlopeNorm(vmin=lo, vcenter=min(max(centre, lo + 1e-6), hi - 1e-6), vmax=hi)


def heat(ax, z, idx, bases, ks, vals, fl, cmap, norm, fmt):
    """One base x k panel at floor fl; the k = 0 column is the flat fee (no floor applies)."""
    g = np.full((len(bases), len(ks)), np.nan)
    keyat = {}
    for bi, b in enumerate(bases):
        for ki, k in enumerate(ks):
            key = (b, k, 0.0 if k == 0 else fl)
            if key in idx:
                g[bi, ki] = vals[idx[key]]
                keyat[bi, ki] = idx[key]
    im = ax.imshow(g, cmap=cmap, norm=norm, aspect="auto", origin="lower")
    for (bi, ki), i in keyat.items():
        ax.text(ki, bi, fmt.format(g[bi, ki]), ha="center", va="center", fontsize=7, color=INK)
        if z["qualifies"][i]:
            ax.add_patch(Rectangle((ki - 0.5, bi - 0.5), 1, 1, fill=False, ec="black", lw=1.6))
        if i == int(z["ref"]):
            ax.add_patch(Rectangle((ki - 0.44, bi - 0.44), 0.88, 0.88, fill=False, ec="#d62728", lw=2.2, ls="--"))
        if i == int(z["j"]):
            ax.plot(ki, bi + 0.3, marker="*", ms=13, color="gold", mec="black", mew=0.8)
    ax.axvline(0.5, color="white", lw=3)
    ax.set_xticks(range(len(ks)), [f"{k:+.0f}" if k else "flat" for k in ks])
    ax.set_yticks(range(len(bases)), [f"{100 * b:.3f}%" for b in bases])
    ax.set_xlabel("depeg slope k   (base fee = base + k × depeg)")
    return im


def tradeoff(ax, z, keys, apy, trd):
    r, j, a = int(z["ref"]), int(z["j"]), int(z["a"])
    stuck = z["n_stuck"]
    lo, hi = float(np.nanmin(trd)), float(np.nanmax(trd))
    ax.fill_between([lo - 5, trd[r]], apy[r], np.nanmax(apy) + 2, color="#2ca02c", alpha=0.07, zorder=0)
    for fl in FLOORS:
        m = np.array([k[2] == fl for k in keys])
        ax.scatter(trd[m], apy[m], s=14 + 1.6 * (20 - stuck[m]) ** 1.35, c=FLOOR_COL[fl], alpha=0.55, ec="white",
                   lw=0.5, label=FLOOR_LAB[fl] + (" (incl. flat fees)" if fl == 0 else ""))
    pf = np.array(sorted(z["pareto"], key=lambda i: trd[i]))
    ax.plot(trd[pf], apy[pf], "-", color=INK, lw=1.2, zorder=3, label="Pareto frontier")
    for n, i in enumerate(pf):
        if i in (r, j, a):
            continue
        b, k, f = keys[i]
        ax.annotate(f"{100 * b:.3f}% k{k:+.0f}" + (f" fl{100 * f:.2f}" if f else ""), (trd[i], apy[i]),
                    xytext=(-8, 7) if n % 2 else (7, -9), textcoords="offset points", fontsize=6.5,
                    color="#333333", ha="right" if n % 2 else "left")
    ax.axvline(trd[r], color="#d62728", ls=":", lw=1)
    ax.axhline(apy[r], color="#d62728", ls=":", lw=1)
    ax.scatter(trd[r], apy[r], s=170, marker="s", fc="none", ec="#d62728", lw=2.2, zorder=5, label="case 2 (0.60% flat)")
    ax.scatter(trd[j], apy[j], s=330, marker="*", c="gold", ec="black", lw=0.9, zorder=6, label="J: joint optimum")
    if a != j:
        ax.scatter(trd[a], apy[a], s=130, marker="^", c="none", ec="black", lw=1.4, zorder=6,
                   label="A: highest APY (any TRD)")
    for i, txt, dx, dy in ((r, "case 2", 18, -30), (j, "J", 18, -14)) + (((a, "A", 12, 10),) if a != j else ()):
        b, k, f = keys[i]
        ax.annotate(f"{txt}: {100 * b:.3f}% k {k:+.0f}" + (f", floor {100 * f:.2f}%" if f else ""),
                    (trd[i], apy[i]), xytext=(dx, dy), textcoords="offset points", fontsize=8.5, fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color="#555555", lw=0.7))
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(matplotlib.ticker.FixedLocator([10, 15, 20, 30, 50, 100, 200, 300, 500, 800]))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlim(lo * 0.85, hi * 1.15)
    ax.set_ylim(np.nanmin(apy) - 0.4, np.nanmax(apy) + 0.6)
    ax.text(lo * 0.88, np.nanmax(apy) + 0.5, "better than case 2 on both", fontsize=8, color="#2ca02c", va="top")
    ax.set_xlabel("mean TRD discount, bp, log scale   (← lower redemption discount is better)")
    ax.set_ylabel("YB APY %   (mean of 20 discovery paths)")
    ax.set_title("Trade-off: every schedule (bigger dot = fewer stuck paths)")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.5, loc="lower right", framealpha=0.92)


def main() -> None:
    z = np.load(ROOT / "study/runs/c3j_cells.npz")
    keys = [tuple(float(x) for x in k) for k in z["keys"]]
    idx = {k: i for i, k in enumerate(keys)}
    apy, trd = 100 * z["mean_yb_apy"], z["mean_trd_mean_bp"]
    r, j = int(z["ref"]), int(z["j"])
    bases = sorted({k[0] for k in keys})
    ks = sorted({k[1] for k in keys}, reverse=True)
    fig = plt.figure(figsize=(19, 10), facecolor="white")
    gs = fig.add_gridspec(2, 4, width_ratios=[1, 1, 1.12, 1.55], wspace=0.32, hspace=0.36,
                          left=0.05, right=0.985, top=0.82, bottom=0.07)
    for row, (vals, cmap, nrm, title, fmt, unit) in enumerate((
            (apy, "RdYlGn", norm_around(apy, apy[r]), "YB APY %", "{:.1f}", "YB APY %"),
            (trd, "RdYlGn_r", norm_around(trd, trd[r]), "mean TRD discount", "{:.0f}", "bp"))):
        for col, fl in enumerate(FLOORS):
            ax = fig.add_subplot(gs[row, col])
            im = heat(ax, z, idx, bases, ks, vals, fl, cmap, nrm, fmt)
            ax.set_title(f"{title}: {FLOOR_LAB[fl]}")
            if col == 0:
                ax.set_ylabel("base fee")
            if col == 2:
                cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.02)
                cb.set_label(f"{unit} (white = case 2)", fontsize=8)
    tradeoff(fig.add_subplot(gs[:, 3]), z, keys, apy, trd)
    b, k, f = keys[j]
    fig.suptitle("Case 3J: is there a fee schedule that raises YB APY without raising the Temporary Redemption "
                 "Discount?", fontsize=14, fontweight="bold", x=0.02, ha="left", y=0.985)
    fig.text(0.02, 0.93,
             f"Search: 133 schedules × 20 path variants, gas 0.3 crvUSD/swap, 2025-03-24 → 2026-11-09 (Binance-hack "
             f"hours excluded). Black outline = TRD mean and p99 no worse than case 2; dashed red = case 2.\n"
             f"★ J (selected on these discovery paths, validated on 20 others) = base {100 * b:.3f}%, k {k:+.0f}"
             + (f", floor {100 * f:.2f}%" if f else ", no floor") +
             f":  {apy[j]:.2f}% YB APY at {trd[j]:.1f} bp mean TRD   vs case 2: {apy[r]:.2f}% at {trd[r]:.1f} bp.",
             fontsize=9.2, color="#444444", va="top")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
