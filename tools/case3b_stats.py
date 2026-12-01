"""Statistics helpers for case 3b: cells x hurdles from fxopt grid runs, paired comparisons with bootstrap CIs.

A 'cell' is one policy setting; its runs differ only by the arbitrageur's entry hurdle (the path variant). Two cells
are compared hurdle by hurdle (paired): the difference d_h = A_h - B_h removes the variance the two share.
- mean, 95% CI: percentile bootstrap over hurdles (10,000 resamples, fixed seed)
- wins: hurdles with d_h > 0; sign-test p-value (two-sided, exact binomial)
- stuck: max 7-day |price_scale/CEX - 1| > 20% (normal runs peak at 6-10%)
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from fxopt.results import read_result_columns

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "study/runs"
STUCK = 0.20
HURDLE = "pool.costs.entry_edge_bps"
_CACHE: dict[str, tuple[list[dict], dict[str, np.ndarray]]] = {}


def grid(name: str) -> tuple[list[dict], dict[str, np.ndarray]]:
    if name in _CACHE:
        return _CACHE[name]
    r = read_result_columns(RUNS / name)
    if int(r.ok_mask.sum()) != r.row_count:
        bad = {o: e for o, e in list(r.failures.items())[:3]}
        raise SystemExit(f"{name}: {r.row_count - int(r.ok_mask.sum())} failed candidates, e.g. {bad}")
    axes = {k: list(v) for k, v in r.grid.axes.items()}
    names = sorted(axes)
    coords = []
    for i in range(r.row_count):
        rem, c = i, []
        for k in reversed(names):
            rem, j = divmod(rem, len(axes[k]))
            c.append(axes[k][j])
        coords.append(dict(zip(names, reversed(c))))
    metrics = {k: np.asarray(r.metrics[k], float) for k in r.available_metrics}
    _CACHE[name] = (coords, metrics)
    return coords, metrics


def cells(name: str) -> dict[tuple, dict[str, np.ndarray]]:
    """{cell key (sorted non-hurdle axis items): metric arrays ordered by hurdle}."""
    coords, m = grid(name)
    groups: dict[tuple, list[tuple[float, int]]] = {}
    for i, c in enumerate(coords):
        key = tuple(sorted((k, v) for k, v in c.items() if k != HURDLE))
        groups.setdefault(key, []).append((c.get(HURDLE, 0.0), i))
    out = {}
    for key, rows in groups.items():
        idx = [i for _, i in sorted(rows)]
        out[key] = {k: v[idx] for k, v in m.items()} | {"hurdle": np.array(sorted(h for h, _ in rows))}
    return out


def stuck(c: dict[str, np.ndarray]) -> np.ndarray:
    return c["max_7d_rel_price_diff"] > STUCK


def boot_ci(d: np.ndarray, n: int = 10000, seed: int = 20261130) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), size=(n, len(d)))].mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def sign_p(wins: int, n: int) -> float:
    k = min(wins, n - wins)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def paired(a: dict[str, np.ndarray], b: dict[str, np.ndarray], key: str = "yb_apy") -> dict:
    if not np.array_equal(a["hurdle"], b["hurdle"]):
        raise SystemExit("paired cells have different hurdles")
    d = 100 * (a[key] - b[key])
    lo, hi = boot_ci(d)
    w = int((d > 0).sum())
    return {"mean": float(d.mean()), "lo": lo, "hi": hi, "wins": w, "n": len(d), "p": sign_p(w, len(d)),
            "sd": float(d.std(ddof=1))}


def fmt(r: dict) -> str:
    return (f"{r['mean']:+5.2f} pt [95% CI {r['lo']:+5.2f}, {r['hi']:+5.2f}] wins {r['wins']:2d}/{r['n']} "
            f"(sign p {r['p']:.3f})")


def summary(c: dict[str, np.ndarray], key: str = "yb_apy") -> str:
    v = 100 * c[key]
    return f"{v.mean():6.2f}% (sd {v.std(ddof=1):4.2f}, stuck {int(stuck(c).sum()):2d}/{len(v)})"
