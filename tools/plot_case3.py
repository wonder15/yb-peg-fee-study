"""Case 3 and the Nov 21 separation in one figure (all values: mean over five arbitrage entry hurdles; dots = each).

Panels: (1) Nov 21 separation, fee policy x YieldBasis settings; (2) base-fee sweeps of the three fee/driver arms;
(3) case 3 grid heatmap, YB APY by base fee x peg_k, with the number of 'stuck' runs per cell; (4) is peg_k < 0 just a
lower average fee? (matched-average flat fees) and the per-trade cost check.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/plot_case3.py [OUT.png]
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from analyze_case3 import by_hurdle  # noqa: E402
from stuck_scan import stuck_mask  # noqa: E402

G = "r3_peg_aware_k_x_base"
BASES = [0.004, 0.005, 0.006, 0.007, 0.008, 0.009]
KS = [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0, 4.0]


def bar(ax, x, runs, colour, label, width=0.35):
    v = 100 * runs["yb_apy"]
    ax.bar(x, v.mean(), width, color=colour, label=label, alpha=0.9)
    ax.scatter(np.full(len(v), x), v, color="black", s=9, zorder=3)
    ax.text(x, v.mean() + 0.15, f"{v.mean():.2f}", ha="center", fontsize=8)


def panel_nov21(ax):
    rows = [("1508 fees\n(crvUSD = $1)", "case1_first_propamm", "nov21_policy1508_yb_current"),
            ("1508 parameters,\npeg-aware fees", "control_case1_params_oracle_tape", "nov21_policy1508aware_yb_current"),
            ("1525 fees\n(peg-aware)", "nov21_policy1525_yb_prop60", "case2_repro")]
    for i, (_lab, a, b) in enumerate(rows):
        bar(ax, i - 0.18, by_hurdle(f"noise_{a}", {}), "#9ecae1",
            "YB prop 60 (donation 1.30%, releverage 1.50%)" if i == 0 else None)
        bar(ax, i + 0.18, by_hurdle(f"noise_{b}", {}), "#3182bd",
            "YB current (donation 0.90%, releverage 1.40%)" if i == 0 else None)
    ax.set_xticks(range(3), [r[0] for r in rows], fontsize=9)
    ax.set_ylabel("YB APY %")
    ax.set_title("Nov 21 separation: which change moved YB APY? (dots = 5 path variants)", fontsize=10)
    ax.legend(fontsize=8, loc="upper left")
    ax.set_ylim(0, 12)
    ax.grid(alpha=0.3, axis="y")


def panel_arms(ax):
    for name, fixed, colour, label, key in (
            (G, {"policy_params.9": 0.0}, "#d62728", "peg-aware fees (case 2 design)", "yb_apy"),
            (G, {"policy_params.9": 0.0}, "#f4a582", "peg-aware fees, YB valued at crvUSD par", "yb_apy_par"),
            ("r3_peg_unaware_base", {}, "#1f77b4", "peg-unaware fees (book at par)", "yb_apy"),
            ("r3_driver_crvusd_base", {}, "#2ca02c", "peg-aware fees + peg-aware price driver", "yb_apy")):
        v = np.array([100 * by_hurdle(name, {**fixed, "policy_params.0": b})[key] for b in BASES])
        x = 100 * np.array(BASES)
        ax.plot(x, v.mean(1), "-o", color=colour, label=label, ms=4)
        ax.fill_between(x, v.min(1), v.max(1), color=colour, alpha=0.12)
    ax.axvline(0.6, color="grey", ls=":", lw=1)
    ax.text(0.605, 0.5, "case 2's\n0.60%", fontsize=8, color="grey")
    ax.set_xlabel("base fee %")
    ax.set_ylabel("YB APY % (line = mean, band = range of 5 path variants)")
    ax.set_title("Fee and driver variants across base fees", fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.3)


def panel_heat(ax, fig):
    cell = lambda b, k: by_hurdle(G, {"policy_params.0": b, "policy_params.9": k})  # noqa: E731
    m = np.array([[100 * cell(b, k)["yb_apy"].mean() for k in KS] for b in BASES])
    s = np.array([[int(stuck_mask(cell(b, k)).sum()) for k in KS] for b in BASES])
    im = ax.imshow(m, cmap="RdYlGn", aspect="auto", origin="lower")
    for i in range(len(BASES)):
        for j in range(len(KS)):
            txt = f"{m[i, j]:.1f}" + (f"\n{s[i, j]}/5 stuck" if s[i, j] else "")
            ax.text(j, i, txt, ha="center", va="center", fontsize=7,
                    color="white" if m[i, j] > 8.5 else ("black" if s[i, j] == 0 else "#444444"),
                    fontstyle="normal" if s[i, j] == 0 else "italic")
    ax.add_patch(plt.Rectangle((KS.index(0.0) - 0.5, BASES.index(0.006) - 0.5), 1, 1, fill=False, ec="black", lw=2))
    ax.set_xticks(range(len(KS)), [f"{k:+.1f}" for k in KS])
    ax.set_yticks(range(len(BASES)), [f"{100 * b:.2f}%" for b in BASES])
    ax.set_xlabel("peg_k: fee change per unit of downside depeg (−2: a 30 bp depeg lowers the base fee by 0.06 pt)")
    ax.set_ylabel("base fee")
    ax.set_title("Case 3 grid: mean YB APY %, peg-aware fees (box = case 2). 'stuck' = price_scale froze for months",
                 fontsize=10)
    fig.colorbar(im, ax=ax, fraction=0.04)


def panel_controls(ax):
    labels, k2, flat, base = [], [], [], []
    for b, f in ((0.007, 0.00645), (0.008, 0.00745), (0.009, 0.00845)):
        labels.append(f"base {100 * b:.1f}%")
        k2.append(by_hurdle(G, {"policy_params.0": b, "policy_params.9": -2.0}))
        flat.append(by_hurdle("r3_flat_matched", {"policy_params.0": f}))
        base.append(by_hurdle(G, {"policy_params.0": b, "policy_params.9": 0.0}))
    for gas in (1.0, 5.0):
        labels.append(f"base 0.60%\ngas {gas:.0f} crvUSD/trade")
        k2.append(by_hurdle("r3_trade_cost", {"policy_params.9": -2.0, "pool.costs.gas_coin0": gas}))
        base.append(by_hurdle("r3_trade_cost", {"policy_params.9": 0.0, "pool.costs.gas_coin0": gas}))
        flat.append(None)
    for i in range(len(labels)):
        for off, runs, colour, lab in ((-0.27, base[i], "#bdbdbd", "flat fee at the base fee (peg_k 0)"),
                                       (0.0, flat[i], "#fdae6b", "flat fee at peg_k −2's time-average fee"),
                                       (0.27, k2[i], "#e6550d", "depeg-scaled fee, peg_k −2")):
            if runs is not None:
                bar(ax, i + off, runs, colour, lab if i == 0 else None, width=0.25)
    ax.set_xticks(range(len(labels)), labels, fontsize=8)
    ax.set_ylabel("YB APY %")
    ax.set_title("Is peg_k < 0 just a lower average fee? And does it survive a per-trade gas cost?", fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    ax.set_ylim(0, 12)
    ax.grid(alpha=0.3, axis="y")


def main(out: str) -> None:
    fig, ax = plt.subplots(2, 2, figsize=(17, 12))
    panel_nov21(ax[0, 0])
    panel_arms(ax[0, 1])
    panel_heat(ax[1, 0], fig)
    panel_controls(ax[1, 1])
    fig.suptitle("Case 3 (depeg-scaled fee) and the Nov 21 separation, 2025-03-24 .. 2026-11-09 (Binance-hack hours "
                 "excluded); every bar = mean of 5 path variants", fontsize=13)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "study/figures/case3_results.png"))

