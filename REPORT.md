# Case 3J: does a depeg-sensitive fee pay, and what does it cost in redemption discount? (2026-12-01)

yb-WETH/crvUSD, simulated over **2025-03-24 → 2026-11-09** on the crvUSD path that actually occurred (Binance-hack
hours excluded), gas 0.3 crvUSD per arbitrage swap. Figures: `study/figures/case3j_joint_search.png` (the search) and
`study/figures/case3j_timeseries.png` (case 1 vs case 2 vs 3J over time). Reproduce: `tools/reproduce_case3j.sh`.

## Verdict

**1. Yes: over the history that occurred, cutting the fee during crvUSD depegs would have earned more YB APY.**
This is conclusive in this model. Base 0.55–0.575% with a slope of −3 to −4 per unit of depeg beats case 2 by
**+1.4 to +1.75 pt/yr**:
- Every 95% CI is above zero, on 20/20 held-out paths.
- The same fee cuts placed at the wrong times lose to the real timing on 20/20 paths (vs the mean of six placebo
  timings, by +2.2 to +2.9 pt).

**2. The gain is not free. It is paid for in Temporary Redemption Discount (TRD).** Every high-APY schedule holds the
pool further from the market for longer, so a withdrawal at a random hour loses more:

| | Case 2 (live) | M (best trade) | A (max APY) |
|---|---|---|---|
| Mean TRD discount | 29 bp | 52 bp | 143 bp |
| Share of hours with a discount above 1% | 9% | 15% | 26% |

No schedule in 133 × 20 runs delivers the large APY gain without the TRD cost.

**3. The sweet spot, with TRD held at case 2's level, is small: +0.36 pt.** The pre-registered joint optimum J
(base 0.60%, k −1, floor 0.50%) earns **+0.36 pt [0.14, 0.58]** (16/20 paths), with TRD unchanged (−4 bp, CI includes
zero). It is safe to deploy, but it is too small to prove the thesis. Its edge over its own placebos is not
significant for 4 of 6 timings.

**4. Recommendation.** The choice is a price, not a fact: how much APY is worth one bp of average redemption
discount? The frontier is in the table below.
- If TRD must not rise, take **J** (+0.36 pt).
- If the team accepts about +23 bp of average discount, take **M (0.575%, k −4, floor 0.50%)** for **+1.40 pt/yr**.
  The discount exceeds 1% in 15% of hours instead of 9%. M is the knee of the frontier: going further, to cell 4 or A,
  adds at most +0.35 pt for 1.7–2.8× M's TRD.
- **Do not deploy A or the case 3b cells without a floor:** they are stuck on 20/20 paths.

All of this rests on one market history (see Limits).
- J's gain is concentrated in the Feb 2026 depeg.
- M's gain is spread over the whole window, because crvUSD sat slightly below par most of the time.

## The three questions

### Q1. Donations unstick a stuck pool: is that in the study? Yes, exactly as on chain, and it is far too slow
- The model runs Twocrypto's `tweak_price`, checked line by line against the Vyper (`twocrypto.hpp` 1300–1458). Its
  two gates:
  - Gate 1: unlocked donation shares are left out of the supply, so `vp_boosted > lp_xcp_profit` opens the rebalance.
  - Gate 2: up to all unlocked donation shares are **burned** to pay for a step, so it can pass
    `new vp ≥ lp_xcp_profit`.
- Donations unlock linearly over 7 days. LT donates the accrued borrower interest on every LevAMM fill (harness
  `yb_2l.hpp donate_interest`, chain `LT._distribute_borrower_fees`).
- Seen in a stuck run (`study/runs/c3j_donation_unstick.txt`, `tools/donation_detail.py`):
  - Sep 2026: unlocked donations build from 0 to 3.0 bp of supply over 7 days (09-15 → 09-22).
  - They are then burned to pay one +0.5% step of `price_scale`.
  - Across the 17 stuck episodes (4 runs), 145 of 163 moves came with a donation burn.
  - **Almost every move in a stuck episode is paid for by donations.**
- Why it does not unstick in practice:
  - Refuel at 0.9%/yr adds **0.25 bp of virtual price per day**.
  - A step costs 4–10 bp, and the profit buffer covers 2–4 bp.
  - So each 0.5% step waits **12–25 days of refuel alone** (measured: one move every 2–6 days, because fees help).
  - Closing a 25–30% gap takes about 60 steps. Most stuck episodes (**10 of 17**) end only when the market comes back.
- Donations are the reason stuck pools move at all, but they cap catch-up at about 3%/month.

### Q2. Is there a sweet spot? Yes, but it is a frontier, not a point (figure 1)
- TRD is computed as YieldBasis defines it: `LT.preview_withdraw / LT.pricePerShare − 1`.
  - Re-implemented from the pool's `calc_withdraw_fixed_out` and the LevAMM `get_x0` (`tools/trd.py`).
  - It agrees with the **live contract to within 0.02 bp** at all 64 on-chain samples (`study/runs/onchain_trd.txt`).
  - Over the period when the live pool ran the native fee, simulated case 0 and the chain both average a
    **1.5 bp** discount (`study/runs/c3j_trd_case0_vs_chain.txt`).
- The search covered 133 schedules: base 0.500–0.650% × slope k 0 to −8 × floor none / 0.45% / 0.50%, each on
  20 path variants.
- The Pareto frontier rises steeply at first, then flattens.

Pareto frontier from discovery (20 paths each; `study/runs/c3j_selection.txt`):

| Schedule | YB APY | Mean TRD | TRD p99 | Stuck paths |
|---|---|---|---|---|
| 0.650% k −1 | 7.97% | 15 bp | 186 bp | 0 |
| *case 2: 0.600% flat (not on the frontier)* | 8.84% | 25 bp | 278 bp | 1 |
| **J: 0.600% k −1, floor 0.50%** | 9.05% | 21 bp | 225 bp | 0 |
| 0.600% k −1 | 9.43% | 27 bp | 299 bp | 2 |
| 0.625% k −6, floor 0.50% | 9.53% | 38 bp | 380 bp | 4 |
| 0.600% k −6, floor 0.50% | 9.83% | 41 bp | 412 bp | 5 |
| **M: 0.575% k −4, floor 0.50%** | 10.20% | 48 bp | 424 bp | 3 |
| 0.550% k −4, floor 0.50% (case 3b cell 4) | 10.63% | 64 bp | 511 bp | 4 |
| **A: 0.550% k −3** (highest APY) | 10.70% | 139 bp | 1,148 bp | 20 |

How to read the heatmap:
- **APY peaks at a base of 0.55–0.575% with any downward slope.** Below 0.55% everything gets worse: the pool sheds
  fees and gets stuck.
- **TRD is mostly set by the base fee and the floor.**
  - Bases of 0.525% and below have 300–780 bp mean TRD, whatever the slope.
  - The 0.50% floor cuts TRD by half or more for the steep slopes.
- Only 6 of 133 schedules are no worse than case 2 on both TRD measures. All are at 0.60% / k −1 or at a base of
  0.65%.
- **High APY is partly bought with stuck time** (`study/runs/c3j_extra.txt`).
  - Across all 2,660 discovery runs, YB APY and mean TRD correlate at −0.72. Within the frontier the relation is
    positive, so the negative overall correlation comes from the low-base schedules that are bad on both counts.
  - The best schedules hold up when stuck paths are dropped: their non-stuck paths keep 10.2–10.7% YB APY at
    40–55 bp TRD. So the gain is not only a stuck-pool artefact.

### Q3. Would a depeg-sensitive fee have paid over the crvUSD path that occurred? (figure 2)
Validation used 20 path variants never used for selection. Every arm ran on the same paths, compared pairwise, at gas
0.3 (`study/runs/c3j_validation.txt`, `c3j_middle.txt`).

| Arm | YB APY | YB at par | Mean TRD | TRD p99 | Hours with discount > 1% | Stuck | LP net APY |
|---|---|---|---|---|---|---|---|
| Case 1 (vote 1508 + YB 60) | 7.63% | 7.63%¹ | 18 bp | 197 bp | 881 | 0/20 | 8.18% |
| **Case 2 (vote 1525, live)** | **8.84%** | 9.40% | 29 bp | 317 bp | 1,230 | 2/20 | 9.09% |
| **J** 0.600% k −1, floor 0.50% | 9.20% | 9.74% | 25 bp | 260 bp | 1,073 | 1/20 | 9.27% |
| **M** 0.575% k −4, floor 0.50%² | 10.24% | 10.79% | 52 bp | 450 bp | 2,154 | 5/20 | n/a |
| Cell 4: 0.550% k −4, floor 0.50% | 10.50% | 11.05% | 86 bp | 646 bp | 2,805 | 8/20 | 9.33% |
| A: 0.550% k −3 | 10.59% | 11.12% | 143 bp | 1,101 bp | 3,715 | 20/20 | 8.92% |

¹ Case 1's harness values the YB book at crvUSD = $1 (its tape has no rate oracle), so compare it at par.
² **M was chosen after seeing discovery**, as the knee of the frontier. It is exploratory, not pre-registered, though
it ran on the same held-out paths. The window has 14,268 hours, so 1,230 hours is 8.6%.

Paired differences vs case 2 (95% bootstrap CI, paths won of 20):

| | YB APY | Mean TRD | TRD p99 | vs mean of its 6 placebos |
|---|---|---|---|---|
| J | **+0.36 pt** [0.14, 0.58], 16/20 | −4 bp [−14, +5] | −57 bp [−155, +31] | +0.56 pt, 13/20 |
| M | **+1.40 pt** [1.22, 1.56], 20/20 | +23 bp [11, 36] | +133 bp [17, 253] | +2.19 pt, 20/20 |
| Cell 4 | +1.66 pt [1.39, 1.91], 20/20 | +58 bp [30, 95] | +329 bp [157, 536] | +2.93 pt, 20/20 |
| A | +1.75 pt [1.49, 2.01], 20/20 | +114 bp [91, 147] | +784 bp [654, 929] | not run |

Against case 1 (at par):
- J beats case 1 by +2.12 pt [1.92, 2.32] on 20/20 paths, at +7 bp TRD [1, 15].
- Case 2 beats case 1 by +1.77 pt on 20/20 paths, at +11 bp TRD [3, 21].
- **The move from 1508 to 1525 already bought most of the APY. It also cost some TRD.**

**Over the path that occurred, where the gain was earned** (quarterly YB growth, mean of 20 paths, not annualised):

| Quarter | Mean depeg | Case 1 | Case 2 | J | M | A |
|---|---|---|---|---|---|---|
| 2025 Q2 (from Mar 24) | 0.0 bp | +3.06% | +3.14% | +3.18% | +3.61% | +3.72% |
| 2025 Q3 | 0.8 bp | +1.45% | +1.81% | +1.85% | +2.16% | +2.12% |
| 2025 Q4 | 1.1 bp | +3.96% | +4.46% | +4.43% | +4.65% | +4.70% |
| **2026 Q1** | **11.8 bp** | +1.74% | +2.48% | **+2.81%** | **+2.98%** | **+3.39%** |
| 2026 Q2 | 3.7 bp | +0.92% | +1.51% | +1.68% | +1.86% | +2.12% |
| 2026 Q3 | 0.8 bp | +0.76% | +1.04% | +1.08% | +1.19% | +1.08% |
| 2026 Q4 (to Nov 9) | 4.6 bp | +0.25% | −0.62% | −0.63% | −0.48% | −0.59% |

- **J's edge over case 2 is earned almost entirely in the Feb 2026 depeg and the quarter after it** (+0.33 and +0.17 pt
  of growth). It is about zero in every calm quarter. Figure 2, panel 3 shows the gap opening in Feb 2026 and staying
  open.
- **M and A earn in every quarter, including Q2 2025, when crvUSD was at par** (+0.47 and +0.58 pt).
  - The real depeg was a few bp below par for long stretches even in "calm" quarters (positive 77% of the time).
  - So M and A charged a lower fee almost all the time, not just in crises.
  - Feb 2026 still gives the single largest quarterly gain (+0.50 pt for M, +0.91 pt for A).
- Only 11–26% of each gain falls inside the 8.5% of hours with crvUSD below −10 bp. The rest is earned outside those
  hours. The mechanism is not "cheap fees during crises". **It is a fee that sits lower whenever crvUSD is soft, with a
  floor stopping it from going too low.**
- That this tracks crvUSD and is not just "a lower fee" is shown by two checks:
  - A flat 0.55% fee (M's average) gives 8.92%, not 10.24%.
  - The same values re-timed (placebos) give 7.3–9.3%.

**When the TRD cost is paid** (figure 2, panels 4–5):
- For J and case 2, TRD episodes coincide in time and size. J pays no extra.
- **M's extra TRD is concentrated in one episode: the Aug–Oct 2026 ETH move.**
  - There, M's pool trailed ETH by about 15% for two months, against about 5% for case 2.
  - Its 7-day mean TRD was about 300 bp for six weeks, with the worst paths near 800 bp.
- So M's +23 bp average is really "most of the time like case 2, plus one bad episode". An LP who had to exit in
  Sep 2026 would have lost about 3% to TRD under M, against about 1% under case 2.
- This is the cost the APY gain buys, and the reason for the rollback trigger in the recommendation.

**How the schedules actually behaved** (`study/runs/c3j_occupancy.txt`; the real depeg was positive 77% of the time,
above 2 bp 27% of the time, and above 10 bp 8.5% of the time):

| Arm | Mean base fee | Time at floor | Base fee at today's −21 / −35 bp |
|---|---|---|---|
| Case 2 | 0.600% | n/a | 0.600% / 0.600% |
| J | 0.581% | 8% | 0.500% / 0.500% |
| M | 0.546% | 28% | 0.500% / 0.500% |
| Cell 4 | 0.529% | 37% | 0.500% / 0.500% |
| A | 0.476% | n/a (no floor) | **~0% / ~0%** |

- With the floor, J, M and cell 4 behave in practice as **"0.50% whenever crvUSD is a few bp below par, otherwise
  slightly under 0.60%"**.
- **A, with no floor, would charge an almost zero base fee in today's market.** That alone rules it out.
- The timing still matters for M:
  - M beats the flat fee nearest its average level (0.55%: 8.92% in validation, stuck 10/20) by +1.3 pt.
  - M beats the mean of its six re-timed placebos by +2.19 pt on 20/20 paths.
- For J, timing is not established. Its placebos are within noise on 4 of 6 timings, so J is close to "case 2 at a
  0.58% average fee with a floor".

## Conclusion

**Q: Would a depeg-sensitive fee have delivered higher YB APY over the crvUSD path that occurred?**
**Yes, in this model and over this window, and the result is robust to path noise and placebo timing:**
- +1.4 pt/yr for M.
- +1.7 pt/yr for the most aggressive schedules.
- 20/20 paths in each case.

**Q: At what cost?** Mainly a higher TRD:
- Every bp of APY beyond about +0.4 pt costs roughly +20 to +70 bp of mean TRD.
- The share of hours with a TRD above 1% rises from 9% to 15–26%.
- LP net APY does not move (−0.2 to +0.2 pt), so the gain is specific to the levered YB position.

**Q: Is there a sweet spot?**
- **With TRD held at case 2's level:** J (0.60%, k −1, floor 0.50%) at **+0.36 pt**. It is statistically real but
  small, and it is not clearly due to depeg timing.
- **With a modest TRD budget:** M (0.575%, k −4, floor 0.50%) at **+1.40 pt for +23 bp of mean TRD**. M is the
  knee of the frontier.
- Beyond M, extra APY is expensive in TRD and in stuck paths.

**Overall: the thesis is supported as a trade-off, not as a free gain.** Whether to deploy is a governance judgement on
the APY-vs-TRD price, and two cautions apply:
- The evidence rests on one history. J's gain comes from one episode (Feb 2026). M's is spread over a period in
  which crvUSD sat a few bp under par most of the time.
- The model's TRD in stressed periods is higher than anything the live pool has shown.

If the team wants to act now, the defensible order is:
1. **J** (no TRD cost).
2. Then **M**, but only with live monitoring of `preview_withdraw / pricePerShare` and a pre-agreed rollback trigger,
   e.g. 7-day mean TRD above 100 bp.

## Limits (what would change the conclusion)
1. **One market history.**
   - There is no out-of-sample period, and the gain is concentrated in Feb 2026.
   - A different depeg pattern could shrink or enlarge it.
   - The 20 paths perturb arbitrage timing only.
2. **Simulated TRD is higher than the chain's for the propAMM settings.**
   - Over the period when the live pool ran the native fee (May–Oct 2026), the chain and simulated case 0 agree:
     1.5 bp mean discount, worst 11.5 bp on chain vs 83 bp simulated.
   - Simulated case 2, J and M reach 100–250 bp in Aug–Sep 2026. The live pool did not run those policies then, so
     this is not a contradiction, but it is unverified.
   - Missing organic flow (20–136 chain swaps/day) makes simulated pools stick more and inflates TRD in every arm.
     Whether it also changes the gaps between arms is untested.
3. **The schedules are untested for an upside depeg (crvUSD > $1).** They are also untested for a sustained −20 to
   −35 bp depeg like today's: the window averaged +3 bp of downside depeg, and today is 7–12× that. J, M and cell 4
   would sit at their 0.50% floor today.
4. **M was picked after looking at discovery.** It was validated on held-out paths, but its selection was not
   pre-registered. J was.
5. **TRD here is for a marginal (one-share) withdrawal, sampled hourly.** Large withdrawals pay more, and minutes-long
   spikes are missed.

## Method
- **Pre-registered** in `tools/make_case3j_configs.py` before any result.
  - Discovery: 126 schedules (`c3j_disc_sched`) plus 7 flat fees (`c3b_disc_flat`) × 20 discovery hurdles = 2,660 runs.
  - J = the highest YB APY with TRD mean and p99 no worse than case 2. A = the highest YB APY overall.
  - Validation on 20 different hurdles, paired, with bootstrap CI (10,000 resamples) and a sign test.
- **TRD on every run:**
  - Each run is replayed to an hourly full trace, its results checked bit-identical to the stored run.
  - TRD is computed by `tools/trd.py` with the crvUSD aggregator LT reads (case 1 included).
  - The trace is then deleted (`tools/trd_batch.py`, about 5,700 replays).
- **Unchanged from case 3b:** the `report_lean_peg2` evaluator, gas 0.3 crvUSD/swap, the Binance-hack exclusion, and
  the case 2 YB settings for every non-case-1 arm.
- **Placebos:** the same six signal files as case 3b (shifted 91/182/273 days, reversed, re-timed to and against
  ETH volatility).

## Files
- **Tools:** `trd.py`, `trd_batch.py`, `onchain_trd.py`, `make_case3j_configs.py`, `case3j_select.py`,
  `case3j_report.py`, `case3j_extra.py`, `case3j_middle.py`, `schedule_occupancy.py`, `trd_sim_vs_chain.py`,
  `trd_case0_vs_chain.py`, `donation_unstick.py`, `donation_in_stuck.py`, `donation_detail.py`,
  `plot_case3j_heatmap.py`, `plot_case3j_timeseries.py`, `run_case3j.sh`, `run_case3j_validation.sh`,
  `reproduce_case3j.sh`.
- **Results:** `study/runs/c3j_{selection,validation,middle,extra,occupancy,trd_vs_chain,trd_case0_vs_chain,
  donation_unstick,donation_monthly}.txt`, `onchain_trd.txt`, `c3j_cells.npz`, and `*/trd.npz` per run.
- **Figures:** `study/figures/case3j_joint_search.png`, `study/figures/case3j_timeseries.png`.
