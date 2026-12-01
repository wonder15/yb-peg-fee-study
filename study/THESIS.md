# Case 3 thesis: crvUSD peg-awareness in the propAMM fee (Wonder)

## Premise (as corrected by Wonder, 2026-11-30)
1. crvUSD has traded below $1 for months; it is materially depegged now.
2. A peg-unaware policy (vote 1508, crvUSD == $1) misprices every trade by the depeg d. A trader brings crvUSD valued
   at $1 when it is worth $1 − d: a d-bp subsidy. Its corrective-swap window is also off by d, so a trade can overshoot
   the true price by up to d in one direction and still get the discount.
3. The primary effect is on toxic-flow protection (the fee threshold and the discount window). Rebalancing cost is a
   second-order effect, through which trades the pool takes or refuses.
4. Hypothesis: the 1508 policy's de facto "base ± depeg" behaviour moved crvUSD liquidity into the YB pool and helped
   APY; realised ETH APY fell when peg-awareness went live (vote 1525). Not proven either way until verified locally;
   the team's change must be tested too.
5. Test both axes; the decision rule is the inequality "fee income given up vs. rebalancing / arbitrage cost saved".

## Verified facts
| Claim | Check | Result |
|---|---|---|
| crvUSD ≈ $0.9962 now | `policy_1525.AGGREGATOR().price()` at block 26530741 (2026-11-30 21:19 UTC) | **$0.996457 (−35.4 bp)**; stored `last_price()` −35.5 bp. Confirmed |
| Depeg persistent for months | `tools/crvusd_depeg_stats.py` on the finalist tape (crvUSD/USDC per 12 s slot) | Below $1 every month since Nov 2025: Nov 2025 −3 bp, Feb 2026 −30 bp (9% of the month < −50 bp), Nov 1–9 2026 −15 bp. Confirmed |
| 1508 policy assumes crvUSD = $1 | verified source of `0xAEa95d55…` | "coin0 (crvUSD) counts as one USD". Confirmed |
| 1525 prices fees at the crvUSD rate | verified source of `0xC4561F25…`, `_coin0_price` | report ÷ aggregator rate before edge and corrective checks. Confirmed |
| 1525 driver still counts crvUSD = $1 | same source, UNITS note | "the driver counts coin0 as one USD". Confirmed |
| Realised APY fell after 1525 | `LT.pricePerShare()` daily, `tools/onchain_peg_and_apy.py` | Oct 1 → Oct 29 (native): −0.21% (−2.7%/yr). Oct 30 → Nov 21 (1508, 22 d): **+0.61% (+10.7%/yr)**. Nov 22 → Nov 30 (1525, 9 d): **−0.35% (−13.4%/yr)**. Direction confirmed; see caveats |

Caveats on the realised APY:
- Short windows. In simulation, rolling 30-day YB APY swings between −10% and +25% on market moves alone.
- Confounded: on Nov 21 the policy, the LevAMM rate (2.6% → 1.8%) and the releverage fee (150 → 140 bp) all changed
  together, while the depeg deepened (Nov mean −15 bp → −35 bp now).
- `pricePerShare` jumped +3.95% between Oct 29 and Oct 30 (1.0038 → 1.0435). Wonder identified it as the Binance-hack
  anomaly. Hourly on-chain reads (`tools/onchain_pps_hourly.py`) time it to 20:00–23:00 UTC Oct 29 (+141 bp, +219 bp,
  +26 bp), nine hours after the 1508 execution (11:38). It coincides with the crvUSD crash on the tape (−131 bp at
  21:00). It is not policy performance and is excluded from the realised comparison, since the case 1 regime is
  measured from Oct 30.
- **The simulations exclude it too:** every config sets `excluded_time_ranges = [[1793304000, 1793347200]]`
  (2026-10-29 20:00 → 10-30 08:00 UTC, until crvUSD is back at its pre-event −11 bp). See `BASELINES.md` for the window
  evidence; pre-exclusion results are in `study/runs_incl_hack/`.

## Mechanism, worked through the 1508 code (downside depeg d: ETH in crvUSD = ETH in USD × (1 + d))
| Swap | Fee edge vs. truth | Corrective window | Effect |
|---|---|---|---|
| crvUSD in, ETH out (pool spot below true) | understated by ≈ d: lower fee | stops ≈ d short of the true price | discount granted while the pool stays under-priced; arb keeps up to capture × d |
| ETH in, crvUSD out (pool spot above true) | overstated by ≈ d: fee up by ≈ capture/(1−capture) × d | extends ≈ d past the true price | fewer trades taken, but a taken trade can overshoot by up to d at a discount |

Wonder's "subsidy, possibly in the direction of the larger move, still qualifying for the discount" matches the second
row's window. The simulator models it: the arbitrageur and the LevAMM trade at the true crvUSD price (`arb_price`) and
take only trades that pay after the policy's fee.

## Data limits
- The study window ends **2026-11-09**. The current −35 bp regime lies outside it. The in-sample analogue is Feb 2026
  (mean −30 bp). Extending the window needs new Binance/Pyth/crvUSD data beyond the team's published inputs.
- There is no meaningful upside depeg in the window (> +10 bp only 0.02% of the time). The upside leg is untestable here.

## Thesis restated (Wonder, 2026-11-30, third message)
PropAMM's purpose is efficient rebalancing from external reports. If toxic-flow protection makes volume fall as a
function of downside depeg extent, then the report channel goes stale during depegs and the pool loses capital
efficiency. A fee that consumes peg state, targeting a constant effective fee, should earn less per trade but make it
up through more trades and better rebalancing, plus rare excess fees in upside depegs, for a higher APY over the window.

## Crux test: does the depeg itself cut volume, and which policy does it affect? (`tools/episode_ab.py`)
Method: two arms identical up to T0 (checked bit for bit: "pre-T0 same = True"). From T0, arm A sees the real crvUSD,
arm B sees crvUSD held at $1. Same ETH path, same Pyth reports, same pool state at T0. 30-day windows; episodes and
placebos were fixed from the monthly depeg table before any result was seen.

(The first attempt, crvUSD at $1 for all 19 months, is unusable as a causal test. Small early differences compound
into a different path, e.g. a 36% price_scale lag in Feb 2026 that the real run never had. That is path drift, not a
depeg effect. Kept in `study/runs/cf_*` and `counterfactual.metrics.txt` only as a record.)

| Episode (depeg mean / min) | Case 1 trades real/$1 | Case 1 YB real − $1 (pt/yr) | Case 2 trades real/$1 | Case 2 YB real − $1 | Case 2 at par |
|---|---|---|---|---|---|
| Feb 2026 (−25 / −367 bp) | **0.53** (2,106 vs 3,983) | **−7.3** | 1.01 | −4.4 | +5.7 |
| Jun 2026 (−8 / −34 bp) | 0.80 | −2.5 | 0.97 | −1.7 | +0.6 |
| Oct 2026 (−7 / −16 bp, hack excluded) | 0.91 | −1.1 | 0.86 | −3.7 | −1.2 |
| placebo Jun 2025 (+0.3 / −5) | 0.93 | −2.5 | 0.96 | −1.3 | −1.1 |
| placebo Aug 2025 (−0.2 / −2) | 1.04 | +0.4 | 1.01 | +0.6 | +0.8 |

Reading (the placebos set the path-noise floor: trades ratio 0.93–1.04, YB ±2.5 pt/yr in 30 days):
1. **The crux is confirmed for the peg-unaware policy (case 1).** Trades fall with depeg extent: 0.53 at −25 bp mean,
   0.80 at −8, 0.91 at −7. The Feb 2026 drop is far outside the placebo band, and YB is −7.3 pt/yr in that window.
   Mechanism: with crvUSD counted at $1, the ETH-in side's edge is overstated by the depeg and its threshold rises
   by ≈ capture/(1−capture) × d.
2. **For the peg-aware policy (case 2) volume does not fall:** trades ratio 1.01 / 0.97 / 0.86. Oct is just outside
   the placebo band; that month had the smallest depeg (min −16 bp once the hack is excluded), so it is not a
   depeg-extent effect. The team's fix already removes the volume suppression the thesis describes.
3. **A residual YB loss remains in case 2** (−4.4 / −1.7 / −3.7 pt/yr). At par it changes sign in Feb (+5.7), so a
   large part is the book being marked down by the depeg (accounting), not lost trading. That residual cannot come
   from the fee (it is already peg-aware). Candidates: the price-scale driver, which still counts crvUSD = $1, and the
   LevAMM's crvUSD-denominated rebalancing.

Case 1 runs on the tape without the rate oracle, so its YB book is also valued at crvUSD = 1 (`yb_apy` = `yb_apy_par`),
while case 2's book reads the aggregator. Case 1 vs case 2 therefore differ in fee peg-awareness *and* book valuation.
At par valuation (anomaly excluded): case 1 7.90% vs the 1508 parameters with peg-aware fees
(`control_case1_params_oracle_tape`) 7.98%. That is +0.08 pt for awareness, within the 0.1 pt noise floor
(it was +0.21 pt with the anomaly included), but only one parameter set, and it is not yet separated from the book valuation.

## Phase 1 and case 3 results (2026-11-30): see `study/CASE3.md`
- Single runs swing 1.6–4.2 pt YB APY on path forking, so every result is now a mean of five path variants, paired.
- Peg-aware price driver: −0.46 pt (0/5). Not the cause of the residual depeg loss.
- Nov 21: the YieldBasis settings change was worth +1.97 pt (5/5) under the 1525 fees. The simulation predicts no APY
  drop from the Nov 21 package.
- Case 3, raising the fee in depegs: loses at every setting (0/5).
- Case 3, lowering the fee in depegs (peg_k −2): +0.88 pt (5/5) at base 0.60%. Mostly equivalent to a lower average
  fee. Gone at 5 crvUSD of gas per trade (−0.46 pt). Lower than −2 gets the pool stuck.

## Case 3b (2026-11-30, second round): see `study/CASE3B.md`
- Held-out validation on 20 new path variants, realistic measured gas (0.3 crvUSD/swap), placebo signals, a
  late-start test, and settle-offset robustness.
- **Cutting the base fee during depegs (base 0.55%, k −2 to −4) beats case 2 by +1.5 to +2.0 pt YB APY.**
  - Every CI is above zero, 19–20 of 20 paths.
  - Every placebo with the same fee cuts at other times does worse than case 2.
  - The deployable variant, with a 0.50% floor: +1.66 pt [1.39, 1.91], stuck 8/20.
- Supersedes the round-1 statements "mostly a lower average fee" and "disappears with gas"; those came from 5
  zero-gas runs mixed with stuck runs.
- Under 1525, volume does not fall with the depeg at a fixed fee (causal ratios 1.01 / 0.97 / 0.86).

## Case 3J (2026-12-01, joint YB APY × TRD optimisation): see `study/CASE3J.md`. This is the final verdict
- TRD (Temporary Redemption Discount, `preview_withdraw / pricePerShare − 1`) is computed hourly for every run. The
  formula matches the live LT to within 0.02 bp.
- **Yes:** over the crvUSD path that occurred, cutting the fee in depegs would have earned more YB APY, robustly.
  - M (0.575%, k −4, floor 0.50%): **+1.40 pt** [1.22, 1.56], 20/20 paths.
  - The same cuts at the wrong times lose (placebos, 20/20).
- **The gain costs redemption discount:** M adds +23 bp of mean TRD (29 → 52 bp). The most aggressive schedules add
  58–114 bp.
- **With TRD held at case 2's level, the joint optimum is small.** J (0.60%, k −1, floor 0.50%) gives +0.36 pt
  [0.14, 0.58] with TRD unchanged.
- **Donation-driven unsticking is modelled exactly as on chain.** It pays for every move of a stuck pool but needs
  12–25 days of refuel per 0.5% step, so 10 of 17 stuck episodes ended only when the market came back.
- One history only. J's gain comes from the Feb 2026 depeg. M's comes from a fee that sat at its 0.50% floor 28% of
  the time, because crvUSD was slightly soft most of the window.

## What this means for "consume peg state to target a constant effective fee"
Under the peg-unaware policy, the true threshold was about base + capture/(1−capture) × d on one side and lower on the
other. Making the fee consume peg state to restore a constant true threshold is exactly what vote 1525 does
(report ÷ crvUSD rate), and the crux test shows it recovers the lost volume. In code, the thesis's mechanism is the
team's change. Two parts of the thesis are not covered by 1525 and remain open:
- **Fee level as a function of depeg** (Axis B: base_eff = base + k·d, both signs of k). Volume is already restored, so
  the remaining question is purely the inequality (fee per trade vs trades and rebalancing).
- **Driver peg-awareness** (`driver_crvusd = 1`): the one component still at crvUSD = $1, and a candidate for the
  residual case 2 loss.
