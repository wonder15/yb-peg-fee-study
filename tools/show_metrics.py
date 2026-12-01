"""Print the stored metrics of one or more fxopt single-candidate runs side by side.

usage (from curve-fx-optimization, via uv):
    uv run --no-sync python ../../tools/show_metrics.py RUN_DIR [RUN_DIR ...]
"""
import sys
from pathlib import Path

import numpy as np
from fxopt.results import read_result_columns


def metrics(run: Path) -> dict[str, float]:
    result = read_result_columns(run, metrics=())
    if result.row_count != 1 or int(result.ok_mask.sum()) != 1:
        raise SystemExit(f"{run}: expected one ok row, got rows={result.row_count} ok={int(result.ok_mask.sum())} "
                         f"failures={result.failures}")
    full = read_result_columns(run, metrics=tuple(result.available_metrics))
    return {name: float(np.asarray(full.metrics[name])[0]) for name in result.available_metrics}


def main(paths: list[str]) -> None:
    runs = {Path(p).name: metrics(Path(p)) for p in paths}
    names = sorted(set().union(*(m.keys() for m in runs.values())))
    width = max(len(n) for n in names)
    print(" " * width + "".join(f"{r:>22}" for r in runs))
    for n in names:
        print(f"{n:<{width}}" + "".join(f"{runs[r].get(n, float('nan')):>22.6g}" for r in runs))


if __name__ == "__main__":
    main(sys.argv[1:])
