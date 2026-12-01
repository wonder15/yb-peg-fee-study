# Case 3b: higher-fidelity test of the depeg-scaled fee (2026-11-30, second round)

> **Superseded as the headline by `study/CASE3J.md` (2026-12-01).** That report adds the Temporary Redemption
> Discount (TRD) to every run and jointly optimises YB APY and TRD. The YB APY results below still hold. But cells
> 1–3 and 5 are stuck on 18–20/20 paths, and their TRD is 4–5× case 2's. Cell 4's mean TRD is 86 bp, against 29 bp
> for case 2.

Inputs: 2025-03-24 → 2026-11-09, Binance-hack hours excluded. Policy: `study/policies/report_lean_peg2.hpp` = case 2
(vote 1525 + current YB settings), plus a depeg-dependent base fee with an optional regime knee, a floor, and a signal
switch for placebos. Identity checks are bit-for-bit: unscheduled = case 2, linear = the round-1 case 3 policy.
Roughly 3,200 full-window runs. Tables in `study/runs/c3b_*.txt`; figure `study/figures/case3b_validation.png`;
reproduce with `tools/reproduce_case3b.sh`.

## Method (fixed before results: `tools/make_case3b_configs.py` docstring)
- **Realistic gas, measured:** 0.3 crvUSD per arbitrage swap, the median of 119 recent swaps on this pool
  (`tools/onchain_gas.py`). The base fee over the window had a median of 0.175 gwei and p90 of 1.5 gwei
  (`tools/onchain_basefee.py`). Sensitivity at 1 and 3 crvUSD.
- **More path variants and held-out validation:**
  - Discovery: 98 cells × 20 entry hurdles (1.000–1.950 bp).
  - The top 5 distinct cells were chosen on discovery only.
  - Every number below is from 20 *different* hurdles (1.025–1.975 bp).
  - Comparisons are paired by hurdle, with a 95% bootstrap CI and an exact sign test.
- **Shrinkage was small:** the top cell went from +2.12 pt in discovery to +1.96 pt in validation.
- One deviation from the pre-registered rule: three cells were bit-identical in discovery (knee 25 and 40 bp at
  k −3), so they counted once.

## The pool's price getting "stuck": real mechanics, not a code artefact
- Twocrypto's `tweak_price` moves `price_scale` only if the stepped state keeps
  `new_virtual_price ≥ lp_xcp_profit`. This is the LP-protection gate, checked line by line against the Vyper source
  (twocrypto-ng @ invariant-change, sha256 7f25b50a…).
- When the pool falls far behind the market, one 0.5% step costs 10–14 bp of virtual price while the buffer above the
  gate is 4–8 bp. Every step fails (100% of attempts for 9 months in the stuck example), so the pool cannot catch up
  until the market comes back to it.
- I reproduced this gate from the trace data independently of the C++ (`tools/stuck_gate_check.py`,
  `study/runs/stuck_gate_check.txt`).
- **The live pool has never been stuck** (`tools/sim_vs_chain.py`, 56 on-chain samples, May–Nov 2026): its gap
  peaked at 5.1%. The simulated native case peaked at 2.8% and case 2 at 12% (Aug 2026), i.e. the simulation is more
  fragile than chain, not less.
- **Partial cause: the model has no organic flow.** On chain I measured 20–136 swaps per day from several senders
  (`tools/onchain_volume.py`); the simulation's arbitrageur makes about 55 per day. Organic fees refill the buffer,
  so missing them makes the simulated pool more likely to get stuck.
- **Valuation check:** the headline YB APY marks the position at the pool's own internal price. The market-price mark
  (`tools/yb_mark_check.py`) agrees within 0.05 pt on the top cell. The gain is not an accounting artefact.

## Your volume question: at a fixed fee, does volume fall during depegs under 1525?
(`tools/volume_vs_depeg.py`)
- **Causal (same market, only crvUSD differs):** trades real ÷ $1 = 1.01 / 0.97 / 0.86 in the three depeg windows,
  vs 0.96 / 1.01 in placebos. **No clear fall.** Under 1508 the ratio fell to 0.53 / 0.80 / 0.91.
- **Observational:** at matched ETH volatility, trades per hour during depegs are 1.0–1.7× the peg rate. Depegs
  coincide with high ETH volatility (correlation +0.35).
- Under 1525 the threshold in USD terms does not rise with the depeg. Your chain (depeg → higher threshold → fewer
  trades) holds for 1508 only.

## Results (validation, 20 hurdles, gas 0.3)
Reference: case 2 design (flat 0.60%), YB APY **8.84%** (sd 0.79, 2/20 stuck).

| Cell (base 0.55% throughout) | YB APY | vs reference [95% CI], wins | vs flat at own base | vs mean of 6 placebos | stuck |
|---|---|---|---|---|---|
| 1: k −3, knee 15 bp (cut stops beyond 15 bp) | **10.80%** | **+1.96 [1.71, 2.21], 20/20** | +1.88, 19/20 | +4.41, 20/20 | 20/20 |
| 2: k −3 linear | 10.59% | +1.75 [1.49, 2.01], 20/20 | +1.67, 19/20 | +3.9, 20/20 | 20/20 |
| 3: k −2, knee 25 bp | 10.45% | +1.62 [0.96, 2.11], 19/20 | +1.54, 17/20 | +3.9, 20/20 | 18/20 |
| 4: k −4, floor 0.50% | 10.50% | +1.66 [1.39, 1.91], 20/20 | +1.59, 18/20 | +2.93, 20/20 | **8/20** |
| 5: k −2 linear | 10.38% | +1.54 [0.91, 2.00], 19/20 | +1.46, 17/20 | +3.87, 20/20 | 18/20 |

**The timing of the cut is what matters.** I ran each cell's identical fee schedule with the depeg signal moved in
time: shifted 91, 182 or 273 days, reversed, re-timed to ETH volatility, and against it. These "placebo" runs carry
the same average fee cut. Every one is **worse than the reference** (5.1–8.5%). Flat fees at the same or lower
average level are also worse: 0.50% flat gives 7.30%. **Cutting only during real depegs** is the positive effect.

**Late-start test** (identical to case 2 until the switch-on date; `tools/case3b_late.py`):
- Cell 4 from 2025-09: +0.99 pt [0.90, 1.08], 20/20 (re-annualised over the active period, +1.36 pt/yr).
- Cell 4 from 2026-01: +0.76 pt [0.70, 0.83], 20/20 (re-annualised, +1.46 pt/yr).
- Cell 1 is similar: +1.34 and +0.99 pt.
- The gain is not one early lucky moment: by quarter it is positive in 6 of 7 quarters, largest in Q1 2026 (the
  Feb depeg; `study/runs/c3b_subwindows.txt`).

**Robustness** (`tools/case3b_gas.py`, `tools/case3b_settle.py`):

| Variation | Cell 1 vs reference | Cell 4 vs reference |
|---|---|---|
| Gas 1 crvUSD/swap | +1.57 pt, 19/20 | +1.61 pt, 20/20 |
| Gas 3 crvUSD/swap | +1.82 pt, 17/20 | +1.53 pt, 16/20 |
| Arb settles 0 s after the block (baseline 1 s) | +2.06 pt, 20/20 | +1.56 pt, 20/20 |
| Arb settles 2 s after the block | +1.97 pt, 20/20 | +1.58 pt, 19/20 |

**Your regime idea** (`study/runs/c3b_pairs.txt`):
- The knee helps a little: stopping the cut beyond 15 bp adds +0.21 pt [0.14, 0.27], 19/20 (cell 1 vs 2).
- Reversing it (raising the fee in deep depegs, k2 +4) loses in discovery.
- The **floor** does what you hoped for stability: cell 4 (floor 0.50%) gets stuck in 8/20 runs vs 20/20, for the
  same YB (−0.08 pt, CI includes 0).
- On the 9 hurdles where neither cell 4 nor flat 0.55% got stuck, cell 4 is +0.66 pt, 8/9.

**Where the gain comes from** (cell vs reference, mean over hurdles; `study/runs/c3b_decomp.txt`):
- LP net APY barely moves: +0.05 / −0.17 / −0.17 / +0.24 / −0.20 pt.
- Fee income is ≈ flat (−1.3 to +0.7), rebalancing cost ≈ flat, arbitrage take +0.3 to +1.5 pt.
- The YB gain comes from the levered position: a pool that trades through depegs keeps its ETH/crvUSD mix closer to
  what the LevAMM needs.
- **Not yet decomposed:** why that raises YB value by about +1.7 pt while LP APY stays level. I don't want to
  overclaim the mechanism.

## Caveats
1. **This is one market history.** The 40 hurdles and 3 settle offsets only perturb it; they do not replace an
   out-of-sample period. Feb 2026 carries the largest share of the gain.
2. **The best cells usually get stuck (cells 1–3: 18–20/20).** In the gate check on the top cell (one discovery run)
   the price target lagged ETH by up to 29% in Sep 2026 and held 23–32% ETH instead of ~50%. That is real Curve
   mechanics, but the live pool never did it, and governance would likely not accept it. **Cell 4 is the deployable
   candidate:** stuck 8/20, +1.66 pt, and every placebo below the reference.
3. **The model has no organic flow,** which biases towards getting stuck; it does not explain the placebo gap.
4. **No upside depeg in the data.** The schedule is untested for crvUSD > $1.
5. **The −35 bp depeg now is outside the data.** Cell 4 would run at its 0.50% floor today.

