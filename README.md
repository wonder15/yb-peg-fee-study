# Should the yb-WETH pool cut its fee when crvUSD depegs?

A simulation study of the YieldBasis yb-WETH/crvUSD Curve pool, 2025-03-24 → 2026-11-09. It asks whether a base fee
that falls when crvUSD trades below $1 would have earned more yield than the live policy, and what it costs in
Temporary Redemption Discount (TRD).

**Report: [`REPORT.md`](REPORT.md).** Figures: `study/figures/case3j_joint_search.png` (the search) and
`study/figures/case3j_timeseries.png` (case 1 vs case 2 vs the optimised schedules over time).

## Result (20 held-out path variants each, gas 0.3 crvUSD per swap)

| Policy | YB APY | vs live policy | Mean TRD |
|---|---|---|---|
| Case 1: Curve vote 1508 | 7.63% | | 18 bp |
| **Case 2: Curve vote 1525 (live)** | **8.84%** | | **29 bp** |
| J: base 0.60%, k = −1, floor 0.50% | 9.20% | +0.36 pt [0.14, 0.58] | 25 bp |
| M: base 0.575%, k = −4, floor 0.50% | 10.24% | +1.40 pt [1.22, 1.56] | 52 bp |

Over the crvUSD history that occurred, cutting the fee during depegs earns more YB APY, and real timing beats placebo
timing. Above about +0.4 pt, the gain is paid for in redemption discount. See REPORT.md for the limits.

## Units and definitions taken as given

| Term | Definition |
|---|---|
| **bp** | basis point = 0.01% = 0.0001 |
| **pt** | percentage point of APY: 8.84% → 9.20% is +0.36 pt |
| **Depeg `d`** | `d = 1 − P`, where `P` is the crvUSD price in USD from the YieldBasis crvUSD aggregator. **`d > 0` is a downside depeg.** `d` is a plain fraction: **1 bp of depeg is `d = 0.0001`, i.e. crvUSD = $0.9999**; crvUSD at $0.9965 is `d = 0.0035` = 35 bp. |
| **Fees** | fractions of trade value: 0.0060 = 0.60% = 60 bp |
| **Slope `k`** | dimensionless: base-fee change per unit of depeg, in the same fractional units. k = −4 means each 1 bp of depeg cuts the fee by 4 bp. |
| **Floor** | the lowest base fee the schedule may charge |
| **YB APY** | annualised growth of the yb-LP position's value, in ETH (`yb_apy`). "At par" values the crvUSD leg at $1. |
| **TRD** | `LT.preview_withdraw(shares) / (LT.pricePerShare() × shares) − 1`, the YieldBasis definition. Negative is a discount. "Mean TRD" is the time-average of `max(0, −TRD)` in bp, sampled hourly, for a one-share withdrawal. |
| **Stuck path** | a run whose `price_scale` trails the market by more than 20% over 7 days |
| **Path variant** | the same history re-run with a different arbitrageur entry hurdle (1.000–1.975 bp). Discovery and validation use disjoint hurdles. |

### How the slope is applied

Every swap, the policy computes:

```
base_fee = clamp( base + k × d ,  floor ,  fallback_fee )        (d is clamped to ±5%)
```

Worked example, schedule M (base 0.575%, k = −4, floor 0.50%):

| crvUSD | `d` | `base + k·d` | Charged base fee |
|---|---|---|---|
| $1.00000 | 0 bp | 0.575% | 0.575% |
| $0.99995 | 0.5 bp | 0.575% − 0.020% = 0.555% | 0.555% |
| $0.99990 | 1 bp | 0.575% − 0.040% = 0.535% | 0.535% |
| $0.99981 | 1.9 bp | 0.575% − 0.075% = 0.500% | 0.500% (floor reached) |
| $0.99650 | 35 bp | 0.575% − 1.400% = −0.825% | **0.500% (floor)** |
| $1.00020 (upside) | −2 bp | 0.575% + 0.080% = 0.655% | 0.655% (regime not tested) |

- With k = −4, the schedule behaves as a switch: about 0.575% at par, and the 0.50% floor once crvUSD is about 2 bp
  below $1. That was 28% of the study window.
- J (k = −1) reaches its floor at 10 bp of depeg.
- In practice, `d` would come from the crvUSD aggregator the live policy already reads (`AGGREGATOR().price()`).
- Only the base fee changes. The live policy's report-capture hinge, fallback fee and price-scale driver are untouched.
  See `study/policies/report_lean_peg2.hpp`: the team's `report_lean.hpp` plus this one formula.

## What is in this repository

| Path | Contents |
|---|---|
| `REPORT.md` | the final report (case 3J) |
| `study/*.md` | earlier rounds: `BASELINES.md`, `CASES.md` (parameters read on chain), `THESIS.md`, `CASE3.md` (round 1), `CASE3B.md` (round 2) |
| `study/figures/` | all figures |
| `study/runs/*.txt` | every result table quoted in the reports; `c3j_cells.npz` is the grid behind figure 1 |
| `study/configs/` | every simulation config (TOML) |
| `study/policies/` | the depeg-fee policy (C++ header) and its build scripts; `signals/README.txt` describes the placebo signals |
| `tools/` | every script that produced the tables and figures; `tools/setup/` builds the toolchain |
| `onchain_snapshots/` | the read-only on-chain reads used (gas, pool state, live TRD) |
| `DOWNLOADS.md` | every download, with sizes and checksums |

Not included, and rebuilt by the scripts:
- **The simulator.** `tools/setup/00_clone_repos.sh` clones it at pinned commits:
  - `curvefi/twocrypto-cpp` @ 9680f62
  - `curvefi/fx-arb-harness` @ cd02298
  - `curvefi/fx-optimization` @ e053e99
  - `yield-basis/yb-research-scripts` @ ba6b4c1
- **About 1.2 GB of generated tapes and signal files.**

## Reproducing

**Requirements:**
- macOS on Apple Silicon.
- Apple clang 15 (Command Line Tools).
- Python 3.14 from python.org, or set `YB_PYTHON` to another interpreter.
- About 10 GB of disk and internet access.

Everything installs inside the repository folder.

```bash
git clone <this repo> yb-peg-fee-study && cd yb-peg-fee-study
export YB_ROOT="$PWD"
./reproduce_all.sh          # ~5 h on a 10-core M4; ends with ALL_DONE
```

Or run single stages (each needs the stages above it in this table):

| Script | Reproduces | Time |
|---|---|---|
| `tools/setup/00…05_*.sh` | toolchain, simulator, data | ~30 min |
| `tools/rerun_excluding_hack.sh` | cases 0, 1, 2; noise floor; episode A/B | ~10 min |
| `tools/reproduce_case3b.sh` | case 3b | ~75 min |
| `tools/reproduce_case3j.sh` | case 3J, the final report | ~2.5 h |
| `tools/onchain_trd.py` | live TRD vs the contracts (may need `SSL_CERT_FILE=/etc/ssl/cert.pem`) | ~5 min |

**What a skeptical reader can check:**
- **Determinism.** Runs are bit-for-bit reproducible on the same build. `tools/trd_batch.py` asserts that every replay
  matches the stored run exactly.
- **Noise floor.** A different floating-point build moves YB APY by about 0.04 pt, so only effects well above 0.1 pt
  count (`study/BASELINES.md`).
- **Pre-registration.** The selection rules are in the docstrings of `tools/make_case3b_configs.py` and
  `tools/make_case3j_configs.py`, written before any result. Reported effects come only from validation paths never
  used for selection. M is the one post-hoc pick, and it is labelled as such.
- **TRD formula.** `tools/trd.py` matches the live contract's `preview_withdraw / pricePerShare` to within 0.02 bp at
  64 blocks (`study/runs/onchain_trd.txt`).
- **Placebos.** The same schedule driven by shifted, reversed or volatility-timed depeg signals
  (`study/policies/signals/README.txt`).

**Known gaps:**
- A few diagnostic tables come from single-trace helper scripts that are not chained into the reproduce scripts:
  `stuck_gate_check`, `stuck_mechanics`, `yb_mark_check`, `c3b_monthly_*`, `c3j_donation_*`.
  - Each script's docstring gives its usage.
  - The first line of each table names the trace it was run on, re-created with
    `fxopt shiftclick <run> --ordinal N --trace-interval 25`.
- The toolchain scripts download arm64 macOS binaries (uv, git-lfs). Other platforms need those URLs changed, and their
  floating-point results may differ at the noise-floor level.
