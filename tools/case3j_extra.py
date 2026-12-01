"""Case 3J extras: (1) J vs case 2 on the validation hurdles where neither run is stuck; (2) discovery: is high YB APY
bought with stuck time? Correlation, across all 133 x 20 discovery runs, of YB APY with TRD and with stuck status,
and the YB APY of non-stuck runs only per cell for the top cells.

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3j_extra.py -> study/runs/c3j_extra.txt
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import RUNS, stuck  # noqa: E402
from case3j_report import arms  # noqa: E402
from case3j_select import label, table  # noqa: E402


def main() -> None:
    out = []
    p = out.append
    A = arms()
    for x in ("J", "A"):
        a, b = A[x][1], A["case 2"][1]
        both = ~stuck(a) & ~stuck(b)
        d = 100 * (a["yb_apy"] - b["yb_apy"])[both]
        dt = (a["trd_mean_bp"] - b["trd_mean_bp"])[both]
        p(f"{x} - case 2 on the {int(both.sum())} validation hurdles where neither is stuck: YB {d.mean():+.2f} pt "
          f"(wins {int((d > 0).sum())}/{len(d)}), TRD mean {dt.mean():+.1f} bp" if both.any() else
          f"{x} - case 2: no hurdle where neither is stuck")
    tab = table()
    apy = np.concatenate([c["yb_apy"] for c in tab.values()])
    trd = np.concatenate([c["trd_mean_bp"] for c in tab.values()])
    st = np.concatenate([stuck(c) for c in tab.values()])
    p(f"discovery, {len(apy)} runs: corr(YB APY, TRD mean) {np.corrcoef(apy, trd)[0, 1]:+.2f}; "
      f"corr(YB APY, log TRD mean) {np.corrcoef(apy, np.log(trd))[0, 1]:+.2f}")
    p(f"   stuck runs: YB APY {100 * apy[st].mean():.2f}%, TRD {trd[st].mean():.0f} bp ({int(st.sum())} runs); "
      f"not stuck: {100 * apy[~st].mean():.2f}%, {trd[~st].mean():.0f} bp ({int((~st).sum())} runs)")
    p("top 12 cells by YB APY using only their non-stuck runs (>= 10 of 20):")
    rows = []
    for k, c in tab.items():
        ok = ~stuck(c)
        if ok.sum() >= 10:
            rows.append((100 * c["yb_apy"][ok].mean(), c["trd_mean_bp"][ok].mean(), int(ok.sum()), k))
    for v, t, n, k in sorted(rows, reverse=True)[:12]:
        p(f"   {label(k):34s} {v:6.2f}%  TRD {t:6.1f} bp  ({n}/20 not stuck)")
    (RUNS / "c3j_extra.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
