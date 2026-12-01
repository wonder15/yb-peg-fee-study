# Baselines: cases 0, 1, 2 (reproduced; ready for the case 3 thesis)

Same inputs for every case: the 2026-11-13 finalist WETH inputs (Binance ETH/USDT × USDC/USDT per 12 s slot, Pyth Pro
ETH/USD reports, crvUSD rates), **2025-03-24 → 2026-11-09**, rebuilt locally and SHA-256-matched to the team's
`finalist-inputs.json`. Same harness settings as the team's live-policy run (`yb-llamalend/sim/weth-live-pyth.toml`):
`active_2l` LevAMM, cash ×3, report-picking arbitrageur (offset 2003), report keeper 3, 1.5 bp entry edge, f64.
Parameters per case: `study/CASES.md` (all read on chain).

**Excluded interval (all configurations, from 2026-11-30):** `excluded_time_ranges = [[1793304000, 1793347200]]`,
i.e. **2026-10-29 20:00 → 10-30 08:00 UTC**, the Binance-hack anomaly (Wonder). The data shows it as a crvUSD crash on
the tape (−8 bp → −131 bp at 21:00, still −45 bp at 02:00, back to the pre-event −11 bp by 08:00) and as a +3.9% step
in on-chain `LT.pricePerShare` over 20:00–23:00. Binance ETH itself stayed within 22 bp of Pyth throughout
(`study/runs/anomaly_scan.txt`), so the anomaly comes in through crvUSD, not the ETH feed. Inside the gap the harness
runs no actors and drops price samples; state is kept and calendar time still counts (protocol_spec.md). The earlier
results, which include the anomaly, are kept in `study/runs_incl_hack/`.

## Results (full window, anomaly excluded)

| Metric | Case 0 pre-propAMM | Case 1 first propAMM (1508 + YB60) | Case 2 current (1525) |
|---|---|---|---|
| **YB APY** (`yb_apy`, LT value in ETH, annualised) | 3.31% | 7.90% | **8.40%** |
| YB APY at crvUSD par (`yb_apy_par`) | 3.31% | 7.90% | **8.96%** |
| YB final growth | +5.45% | +13.19% | **+14.06%** |
| YB 60-day GM APY | ~0% | 6.35% | 7.38% |
| YB worst 60-day window | −5.97% | **+1.29%** | −8.73% |
| YB max hourly drawdown (external NAV) | 4.72% | 3.92% | **2.34%** |
| LP net APY (`apy_net`) | 6.43% | 8.23% | **9.00%** |
| Max 7-day price_scale gap | 11.4% | 9.0% | **8.6%** |
| Arbitrage trades | 22,875 | 42,974 | 31,613 |
| LevAMM releverage trades | 21,259 | 10,328 | 11,449 |
| Arbitrageur profit (crvUSD) | 2.13 M | 3.25 M | 2.48 M |
| LP fee income (crvUSD) | 32.1 M | 28.6 M | 29.6 M |

Effect of the exclusion (vs `runs_incl_hack/`): YB APY +0.11 / +0.11 / +0.13 pt for cases 0 / 1 / 2. In the
simulation, every policy lost value during those 12 hours: arbitrageurs traded the crvUSD crash against the pool.
The ranking and the case-to-case gaps are unchanged within the noise floor: case 2 − case 1 is +0.50 pt (was +0.48).

Figure: `study/figures/cases_0_1_2.png`, all cases on one timeline (price_scale, YB growth, rolling YB APY, LP growth,
price_scale gap, fee, trade counts).

## Validation

- **Case 2 matches the team's published run** (`yb-llamalend/README.md`, figure `runs/weth-live-pyth/shiftclick.png`).
  The team's run includes the anomaly, so this check uses `runs_incl_hack/case2_repro`: LP net APY 8.97% vs 9.0%;
  YB APY at par 8.84% vs 8.90%; 60d LP GM 8.28% vs 8.29%; YB releverage 8.27% vs 8.33%; worst 7-day price_scale gap
  8.58% vs 8.6%; releverage trades 11,484 vs 11,360. The figures match panel by panel.
- **Noise floor** (`study/runs/noise_floor.metrics.txt`, anomaly excluded): the same case 2 config built with
  `-ffp-contract=off` gives YB APY 8.37% vs 8.40% (Δ 0.04 pt), YB par 8.92% vs 8.96%, releverage trades 11,587 vs
  11,449. That matches the gap to the team's figures (≈ 0.06 pt), consistent with floating-point path divergence
  (their x86 build vs this arm64 build). **A case 3 improvement must clearly exceed ~0.1 pt of YB APY to count.**
- **Deterministic:** a clean re-run of `tools/reproduce_baselines.sh` reproduced every metric bit for bit.
- **Case 1 sensitivity to report pricing** (`control_case1_params_oracle_tape`): the case 1 parameters with case 2's
  crvUSD-rate oracle give YB APY 7.45% / par 7.98% (vs 7.90% / 7.90%). Either way case 1 < case 2.

## Observations (for the thesis discussion; inference, not proof)

- Case 1 → case 2 gained +0.5 pt YB APY (+1.1 pt at par) with **fewer** arbitrage trades (31.6k vs 43.0k) and 0.8 M
  less arbitrage profit, through a higher base/fallback fee, higher capture and a shorter relax window. That cuts the
  arb's share without losing tracking: the max gap fell from 9.0% to 8.6%.
- Case 2's weak spot is visible in the figure: the Jan–Feb 2026 sell-off. Its worst 60-day YB window is −8.7%, against
  +1.2% for case 1, with sharp dips in YB growth while price_scale lagged. The other lag episode is Aug 2026, a +16% rally
  where every policy's price_scale trailed the market by up to ~11%. Those lag episodes are where a peg/price-scale
  thesis could find room.

Reproduce everything: `source env.sh && tools/reproduce_baselines.sh` (~2 min). To reproduce the baselines plus
controls, counterfactuals, noise floor and episode A/B: `tools/rerun_excluding_hack.sh` (~4 min).
