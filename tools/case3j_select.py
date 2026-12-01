"""Case 3J, step 2: score every discovery cell on YB APY and TRD, pick the joint optimum (pre-registered rule in
tools/make_case3j_configs.py), write the validation configs. Discovery data only.

TRD per run (study/runs/<run>/trd.npz, tools/trd_batch.py): discount = max(0, -TRD) hourly, in bp. Primary = the TRD a
withdrawer actually gets (LT reads the crvUSD aggregator); the peg-neutral TRD (aggregator = 1) is reported beside it.
Cell value = mean over the 20 discovery hurdles.

Rule (fixed before results): J = highest mean YB APY among cells with TRD_mean <= reference AND TRD_p99 <= reference.
If no cell qualifies: J = lowest TRD_mean among cells whose YB APY beats the reference. A = highest YB APY overall.
Pareto set = cells not dominated on (YB APY up, TRD_mean down).

usage (from curve-fx-optimization): uv run --no-sync python ../../tools/case3j_select.py
output: study/runs/c3j_selection.txt, study/runs/c3j_cells.npz (for the figures), study/configs/c3j_val_*.toml
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from case3b_stats import RUNS, cells, grid, stuck  # noqa: E402

TRD_KEYS = ("trd_mean_bp", "trd_p99_bp", "trd_max_bp", "hours_over_100bp", "trd_par_mean_bp", "trd_par_p99_bp")
REF = (0.006, 0.0, 0.0)


def attach_trd(run: str) -> None:
    """Add the per-ordinal TRD summaries of trd.npz to the run's cached metrics (same ordinal order)."""
    _, m = grid(run)
    with np.load(RUNS / run / "trd.npz") as z:
        if not np.array_equal(z["yb_apy"], m["yb_apy"]):
            raise SystemExit(f"{run}: trd.npz does not match results.npz")
        for k in TRD_KEYS:
            m[k] = np.asarray(z[k], float)


def table() -> dict[tuple[float, float, float], dict[str, np.ndarray]]:
    """{(base, k, floor): metric arrays over the 20 discovery hurdles}."""
    for r in ("c3j_disc_sched", "c3b_disc_flat"):
        attach_trd(r)
    out = {}
    for key, c in cells("c3j_disc_sched").items():
        d = dict(key)
        out[(d["policy_params.0"], d["policy_params.9"], d["policy_params.13"])] = c
    for key, c in cells("c3b_disc_flat").items():
        out[(dict(key)["policy_params.0"], 0.0, 0.0)] = c
    return out


def label(c: tuple[float, float, float]) -> str:
    b, k, f = c
    return f"base {100 * b:.3f}% k {k:+.0f}" + (f" floor {100 * f:.2f}%" if f else "")


def pareto(keys: list, apy: np.ndarray, trd: np.ndarray) -> list:
    return [keys[i] for i in range(len(keys))
            if not np.any((apy >= apy[i]) & (trd <= trd[i]) & ((apy > apy[i]) | (trd < trd[i])))]


def main() -> None:
    tab = table()
    keys = sorted(tab)
    mean = {m: np.array([tab[k][m].mean() for k in keys]) for m in ("yb_apy",) + TRD_KEYS}
    n_stuck = np.array([int(stuck(tab[k]).sum()) for k in keys])
    r = keys.index(REF)
    ok = (mean["trd_mean_bp"] <= mean["trd_mean_bp"][r]) & (mean["trd_p99_bp"] <= mean["trd_p99_bp"][r])
    ok[r] = False
    if ok.any():
        j = int(np.flatnonzero(ok)[np.argmax(mean["yb_apy"][ok])])
        rule = "highest YB APY with TRD_mean and TRD_p99 no worse than case 2"
    else:
        better = mean["yb_apy"] > mean["yb_apy"][r]
        j = int(np.flatnonzero(better)[np.argmin(mean["trd_mean_bp"][better])])
        rule = "fallback: lowest TRD_mean among cells beating case 2 on YB APY"
    a = int(np.argmax(mean["yb_apy"]))
    front = pareto(keys, mean["yb_apy"], mean["trd_mean_bp"])
    out: list[str] = []
    p = out.append
    p("== Case 3J discovery: 133 cells x 20 discovery hurdles, gas 0.3 crvUSD/swap. Cell = mean over hurdles.")
    p("   TRD = Redemption / Fundamental - 1, hourly; discount = max(0, -TRD) in bp. 'par' = aggregator held at 1.")
    hdr = (f"{'cell':34s} {'YB APY':>7s} {'TRD mean':>8s} {'TRD p99':>8s} {'worst':>7s} {'h >1%':>6s} "
           f"{'par mean':>8s} {'par p99':>8s} {'stuck':>5s}")

    def row(i: int, tag: str = "") -> str:
        return (f"{label(keys[i]):34s} {100 * mean['yb_apy'][i]:6.2f}% {mean['trd_mean_bp'][i]:7.1f}  "
                f"{mean['trd_p99_bp'][i]:7.1f}  {mean['trd_max_bp'][i]:6.0f}  {mean['hours_over_100bp'][i]:6.0f} "
                f"{mean['trd_par_mean_bp'][i]:7.1f}  {mean['trd_par_p99_bp'][i]:7.1f}  {n_stuck[i]:3d}/20 {tag}")
    p(hdr)
    p(row(r, "<- reference (case 2)"))
    p(row(j, f"<- J ({rule})"))
    p(row(a, "<- A (highest YB APY)"))
    p(f"-- qualifying cells (TRD no worse than case 2 on mean and p99): {int(ok.sum())}")
    p("-- Pareto set on (YB APY up, TRD mean down), by YB APY:")
    for k in sorted(front, key=lambda c: -mean["yb_apy"][keys.index(c)]):
        p(row(keys.index(k)))
    p("-- all cells by YB APY:")
    for i in np.argsort(-mean["yb_apy"]):
        p(row(int(i), "*" if ok[i] else ""))
    (RUNS / "c3j_selection.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    np.savez(RUNS / "c3j_cells.npz", keys=np.array(keys), n_stuck=n_stuck, qualifies=ok, ref=r, j=j, a=a,
             pareto=np.array([keys.index(k) for k in front]), **{f"mean_{m}": v for m, v in mean.items()})
    from make_case3j_configs import validation  # noqa: PLC0415
    sel = {"J": list(keys[j])}
    if a != j:
        sel["A"] = list(keys[a])
    validation(sel)


if __name__ == "__main__":
    main()
