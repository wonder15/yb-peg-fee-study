# Case definitions: reconstructed from on-chain governance

Primary sources only. These are the executed Curve ownership votes (decoded scripts from `prices.curve.finance`) and
the deployed `YBOraclizedPolicy` constructor arguments (verified source on Blockscout). Press summaries are cited
only where they agree with these.

Pool: yb-WETH/crvUSD Twocrypto `0x656341Ef90b622c6634e0573772FfB7f3669b9f3`, LevAMM `0x5f8D24F33Cc5a1D5D1bf012261E6A2214C92233c`.
Pyth Pro feed 2 (ETH/USD), channel 4 (`fixed_rate@1000ms`), report window -6 s .. +12 s.

| | **Case 0: pre-propAMM** (reference) | **Case 1: first propAMM** | **Case 2: current** |
|---|---|---|---|
| Governance | n/a (native pool) | Curve ownership vote **1508**, executed 2026-10-29 11:38 UTC (tx `0x81f0fd58…`) + YB proposal 60 | Curve ownership vote **1525**, executed 2026-11-21 18:26 UTC (tx `0x829f4db1…`) + follow-up YB vote |
| Policy contract | none (native Twocrypto fee curve) | `0xAEa95d551154443E73565bE724d59D63d72f8A7d` | `0xC4561F25034Bc70CED5f034E863dD150f2bA763a` |
| Fee model | native: `mid_fee` 1.36%, `out_fee` 2.82%, `fee_gamma` 0.00496 | report fee | report fee |
| `base_fee` | n/a | **50 bp** (`50000000` / 1e10) | **60 bp** (`60000000`) |
| `capture` | n/a | **0.675** | **0.80** |
| `fallback_fee` | n/a | **175 bp** (`175000000`) | **200 bp** (`200000000`) |
| `relax_time` | n/a | **300 s** | **90 s** |
| `fast_half_life` | n/a (pool EMA, `ma_time` 865 s) | **4800 s** (80 min) | **5400 s** (90 min) |
| `slow_half_life` | n/a | **9600 s** (160 min) | **10800 s** (180 min) |
| `trend_gate` | n/a | **70 bp** (`7e15`) | **75 bp** (`7.5e15`) |
| `step_cap` | n/a | **50 bp** (`5e15`) | **50 bp** (`5e15`) |
| `report_lifetime` | n/a | **5400 s** | **5400 s** |
| `reserved_profit_fraction` | 45% (`4500000000`, template) | **43%** (`4300000000`, set by vote 1508) | **43%** (unchanged; vote 1525 sets only the BTC pools' RPF) |
| Report pricing | n/a | USD report used directly (no rate oracle) | report × crvUSD aggregator (`BANK` `0x8a0f866d…`): the market's crvUSD rate |
| Donation APY (pool) | 5% template default | **2.60%** (YB prop 60, per Defiprime's reading of the executable proposal) | **0.90%** (LevAMM rate 1.80% on crvUSD debt; read on chain at block 26487413 by `yb-llamalend/sim/weth-live-pyth.toml`) |
| LevAMM releverage fee | 1.30% (pre-vote) | **1.50%** (YB prop 60) | **1.40%** |
| LT ratio gate | none | 1 bp (`ratio_tolerance` 1e14) | 1 bp |
| A / gamma / `ma_time` / `adjustment_step_max` | 5 / 1e-4 / 865 / 0.5% | same | same |

## Simulator mapping (`report_lean`, 9 parameters)

`report_lean.hpp` is the C++ research model that `YBOraclizedPolicy` ports line by line. Parameter order: `base_fee,
capture, fallback_fee, relax_time_s, fast_half_life_s, slow_half_life_s, trend_gate, step_cap, report_lifetime_s`.

- Case 1: `[0.0050, 0.675, 0.0175, 300, 4800, 9600, 0.0070, 0.0050, 5400]`, RPF 0.43, donation 0.026, releverage 0.015
- Case 2: `[0.0060, 0.80, 0.0200, 90, 5400, 10800, 0.0075, 0.0050, 5400]`, RPF 0.43, donation 0.009, releverage 0.014
  (identical to the team's own `yb-research-scripts/yb-llamalend/sim/weth-live-pyth.toml`)

## On-chain confirmation (read-only `eth_call`, `tools/onchain_state.py`, `tools/onchain_pool.py`)

LevAMM `rate()` / `fee()` and pool settings at the case boundaries:

| Block (UTC) | LevAMM rate | → pool donation APY | Releverage fee | Pool RPF | mid / out fee | `ma_time` |
|---|---|---|---|---|---|---|
| 26291087 (2026-10-28 12:00, before 1508) | 3170979198/s = 10.00% APR | 5.00% | 1.30% | 45% | 1.36% / 2.82% | 600 |
| 26316189 (2026-11-01, after 1508 + YB60) | 824454591/s = 2.60% APR | **1.30%** | 1.50% | 43% | same | 600 |
| 26380784, 26463338 (through 2026-11-21) | unchanged | 1.30% | 1.50% | 43% | same | 600 |
| 26481282 (2026-11-24, after 1525) | 570776255/s = 1.80% APR | 0.90% | 1.40% | 43% | same | 600 |

Resolutions:
1. **YB proposal 60:** the 2.60% is the LevAMM *rate on the debt*, which gives a pool donation APY of **1.30%** (the
   team's convention: 1.80% rate → 0.90% donation). Defiprime's "donation APY of 2.60%" is the rate, not the pool's
   donation. Case 1 uses donation 0.013 and releverage fee 0.015.
2. **Case 1 report pricing:** the harness applies its crvUSD rate oracle exactly when the block tape carries the
   `oracle_*` arrays (`event_loop.hpp`, `oracle_on`). Case 1 uses the same tape with only those four arrays removed
   (`tools/make_usd_report_tape.py`), so fees price off the USD report as the 1508 policy does. Sensitivity control
   `control_case1_params_oracle_tape`, the case 1 parameters with the case 2 oracle: YB APY 7.45% (vs 7.90%),
   YB APY at par 7.98% (vs 7.90%). Figures are with the 2026-10-29/30 Binance-hack anomaly excluded (see BASELINES.md);
   with it included they were 7.44% / 8.00% vs 7.79%.
3. **Case 0:** native fees, RPF 45%, donation 5.00% and releverage fee 1.30% are all read on chain.
   `ma_time` 600 on chain is the half-life; the simulator's 865 is the same EMA as an e-folding time (600 / ln 2).
