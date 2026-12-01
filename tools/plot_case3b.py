"""Case 3b figure: validation results (20 hurdles never used for selection, gas 0.3 crvUSD per swap).

Panels: (1) YB APY of the reference, flat fees and the 5 selected depeg cells (dots = hurdles, x = stuck runs);
(2) each cell vs its six placebo signals (same fee cuts at other times); (3) the late-start test (schedule switched on
mid-window vs the same code held at 0.60%); (4) robustness: gas 0.3 / 1 / 3 crvUSD and arbitrage settle offset 0 / 2 s.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/plot_case3b.py [OUT.png]
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import cells, paired, stuck  # noqa: E402

REF = (("policy_params.0", 0.006),)
REAL = (("policy_params.14", 0.0),)
CELL_LABELS = ["1: 0.55% k−3\nknee 15bp", "2: 0.55% k−3", "3: 0.55% k−2\nknee 25bp", "4: 0.55% k−4\nfloor 0.50%",
               "5: 0.55% k−2"]
PLACEBOS = {2.0: "+91 d", 3.0: "+182 d", 4.0: "+273 d", 5.0: "reversed", 6.0: "ETH-vol", 7.0: "anti-vol"}


def dots(ax, x, c, colour, width=0.6):
    v = 100 * c["yb_apy"]
    s = stuck(c)
    ax.bar(x, v.mean(), width, color=colour, alpha=0.85)
    jitter = np.linspace(-width / 3, width / 3, len(v))
    ax.scatter(x + jitter[~s], v[~s], s=8, color="black", zorder=3)
    ax.scatter(x + jitter[s], v[s], s=14, color="black", marker="x", zorder=3)
    ax.text(x, v.max() + 0.15, f"{v.mean():.2f}", ha="center", fontsize=8)


def panel_main(ax):
    flat = cells("c3b_val_flat")
    xs, labels = [], []
    for i, (k, c) in enumerate(sorted(flat.items())):
        dots(ax, i, c, "#d62728" if k == REF else "#bdbdbd")
        xs.append(i)
        labels.append(f"flat\n{100 * dict(k)['policy_params.0']:.3f}%")
    off = len(xs) + 0.5
    for i in range(5):
        dots(ax, off + i, cells(f"c3b_val_top{i + 1}")[REAL], "#2ca02c")
        xs.append(off + i)
        labels.append(CELL_LABELS[i])
    ax.set_xticks(xs, labels, fontsize=7)
    ax.set_ylabel("YB APY %")
    ax.set_title("Validation: flat fees (red = case 2's 0.60%) and the 5 selected depeg-scaled cells "
                 "(dot = hurdle, x = stuck run)", fontsize=10)
    ax.grid(alpha=0.3, axis="y")
    ax.set_ylim(0, 13)


def panel_placebo(ax):
    w = 0.11
    for i in range(5):
        g = cells(f"c3b_val_top{i + 1}")
        ax.bar(i - 3.5 * w, 100 * g[REAL]["yb_apy"].mean(), w, color="#2ca02c",
               label="real depeg timing" if i == 0 else None)
        for j, (s, lab) in enumerate(PLACEBOS.items()):
            ax.bar(i + (j - 2.5) * w, 100 * g[(("policy_params.14", s),)]["yb_apy"].mean(), w,
                   color=plt.cm.Greys(0.35 + 0.1 * j), label=f"placebo: {lab}" if i == 0 else None)
    ref = cells("c3b_val_flat")[REF]
    ax.axhline(100 * ref["yb_apy"].mean(), color="#d62728", ls="--", lw=1, label="reference (case 2, 0.60%)")
    ax.set_xticks(range(5), CELL_LABELS, fontsize=7)
    ax.set_ylabel("mean YB APY %")
    ax.set_title("The same fee cuts at the wrong times (placebos) all do worse than the reference", fontsize=10)
    ax.legend(fontsize=7, ncol=2, loc="lower right")
    ax.grid(alpha=0.3, axis="y")
    ax.set_ylim(0, 12)


def bars_ci(ax, x, rs, colour, label=None, width=0.6):
    ax.bar(x, [r["mean"] for r in rs], width, color=colour, label=label)
    ax.errorbar(x, [r["mean"] for r in rs], yerr=[[r["mean"] - r["lo"] for r in rs], [r["hi"] - r["mean"] for r in rs]],
                fmt="none", color="black", capsize=3)


def panel_late(ax):
    rows = []
    for name, sig, lab in (("cell4", (8.0, 9.0, 10.0), "cell 4"), ("cell1", (11.0, 12.0, 13.0), "cell 1")):
        g = cells(f"c3b_late_{name}")
        ctrl = g[(("policy_params.14", sig[2]),)]
        for s, start in ((sig[0], "from 2025-09"), (sig[1], "from 2026-01")):
            rows.append((f"{lab}\n{start}", paired(g[(("policy_params.14", s),)], ctrl)))
    x = np.arange(len(rows))
    bars_ci(ax, x, [r for _, r in rows], "#2ca02c")
    for i, (_, r) in enumerate(rows):
        ax.text(i, r["hi"] + 0.05, f"{r['mean']:+.2f}\n{r['wins']}/20", ha="center", fontsize=8)
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(x, [lab for lab, _ in rows], fontsize=8)
    ax.set_ylabel("YB APY pt/yr vs the same code held at 0.60%")
    ax.set_title("Late start: identical to case 2 until the switch-on date, schedule after (95% CI)", fontsize=10)
    ax.grid(alpha=0.3, axis="y")


def panel_robust(ax):
    base = {"ref": cells("c3b_val_flat")[REF], "cell1": cells("c3b_val_top1")[REAL],
            "cell4": cells("c3b_val_top4")[REAL]}
    settings = [("gas 0.3\n(measured)", base)]
    for gas in (1.0, 3.0):
        settings.append((f"gas {gas:.0f}", {a: cells(f"c3b_gas_{a}")[(("pool.costs.gas_coin0", gas),)]
                                           for a in ("ref", "cell1", "cell4")}))
    for off in (0.0, 2.0):
        settings.append((f"settle {off:.0f} s", {a: cells(f"c3b_settle_{a}")[(("pool.run.arb_settle_offset_s", off),)]
                                                for a in ("ref", "cell1", "cell4")}))
    x = np.arange(len(settings))
    for j, (arm, colour) in enumerate((("cell1", "#2ca02c"), ("cell4", "#98df8a"))):
        bars_ci(ax, x + (j - 0.5) * 0.35, [paired(g[arm], g["ref"]) for _, g in settings], colour,
                label=arm.replace("cell", "cell "), width=0.35)
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xticks(x, [lab for lab, _ in settings], fontsize=8)
    ax.set_ylabel("YB APY pt/yr vs reference (95% CI)")
    ax.set_title("Robustness: arbitrage gas per swap, and when the arbitrageur settles", fontsize=10)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, axis="y")


def main(out: str) -> None:
    fig, ax = plt.subplots(2, 2, figsize=(18, 12))
    panel_main(ax[0, 0])
    panel_placebo(ax[0, 1])
    panel_late(ax[1, 0])
    panel_robust(ax[1, 1])
    fig.suptitle("Case 3b: depeg-scaled fee, validated on 20 path variants not used for selection "
                 "(gas 0.3 crvUSD/swap, Binance-hack hours excluded)", fontsize=13)
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "study/figures/case3b_validation.png"))

