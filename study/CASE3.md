# Phase 1 and case 3: results (2026-11-30)

> **Round 1, superseded.** The claims "mostly a lower average fee" and "gone with gas" came from 5 zero-gas runs mixed
> with stuck runs. They are superseded by `study/CASE3B.md` (held-out validation, measured gas, placebos), and the
> final verdict is in `study/CASE3J.md` (joint YB APY × TRD). The Nov 21 2×2 below was not re-run at the higher
> fidelity.

Same inputs as every baseline: 2025-03-24 → 2026-11-09, Binance-hack hours excluded. About 900 full-window runs.
Tables: `study/runs/case3.txt`, `case3_ext.txt`, `flat_control.txt`, `stuck_scan.txt`. Figure:
`study/figures/case3_results.png`. Reproduce: `tools/reproduce_case3.sh`.

## Method change forced by the data: one run is not enough
Re-running the same configuration with the arbitrageur's entry hurdle at 1.0 / 1.25 / 1.5 / 1.75 / 2.0 bp (1.5 is the
baseline; the hurdle is a realistic unknown) swings full-window YB APY by **1.6–4.2 pt**:
- Case 2 runs 8.03 → 9.90%; case 1 runs 6.68 → 8.54%.
- The cause is path forking. In `fork_flat055.txt`, two runs that differ only by 0.25 bp of hurdle split in April
  2025. From then on, one pool's price_scale **stays near $1,850 until January 2026 while ETH goes to $4,400**. The
  final YB values end up 6.2% apart.
- I call such runs "stuck": their max 7-day price_scale gap is above 20%, where normal runs peak at 6–10%.
- Stuck runs are common at base fees of 0.55% and below. At 0.60% and above they almost never happen.

The earlier 0.1 pt bar (the FMA-only rebuild) understated this. Every comparison below therefore uses **five path
variants per configuration, paired by hurdle**. "Wins 5/5" means the effect has the same sign on every path.

## A. Peg-aware price driver (`driver_crvusd = 1`): no help
Making case 2's price-scale driver also read the real crvUSD price **lowers** YB APY:
- At case 2's 0.60%: −0.46 pt, wins 0/5.
- At other base fees: −0.55 to +0.09 pt.
- Worst 60-day window: −1.95 pt.

It is not the cause of case 2's residual depeg loss. That residual is mostly the book mark-down (THESIS.md).

## B. Nov 21 separation: what drove the realised APY change
Fee policy × YieldBasis settings, mean YB APY over the five paths (each switch was made with everything else fixed):

| | YB prop 60 (donation 1.30%, releverage 1.50%) | YB current (donation 0.90%, releverage 1.40%) |
|---|---|---|
| 1508 fees (crvUSD = $1) | 7.67% | 7.87% (3 of 5 paths stuck) |
| 1508 parameters, peg-aware fees | 7.67% | 8.59% (2 of 5 stuck) |
| 1525 fees (peg-aware) | 6.86% | **8.83%** |

- **The YieldBasis settings change was the larger lever.** Under the 1525 fees it adds **+1.97 pt, wins 5/5**.
- **The 1525 fees alone were worse under the old YB settings:** −0.81 pt vs 1508, wins 0/5. They only pay off together
  with the lower donation (the votes were designed as a package).
- **In the simulation, nothing in the Nov 21 changes predicts a lower APY.** The current setup (case 2) is the best
  stable cell. The −13.4%/yr realised over 9 days is then most plausibly the deeper depeg marking the crvUSD book down
  (−35 bp now) plus market noise. That is consistent with the realised-APY caveats in THESIS.md.
- The 1508 policy with the current YB settings is unstable: 3 of 5 paths stuck, max 7-day gap up to 23%.

## C. Case 3: the depeg-scaled fee `base_eff = base + peg_k × (1 − q)`
`study/policies/report_lean_peg.hpp` is report_lean plus one parameter. At peg_k = 0 it reproduces case 2 bit for
bit (checked). With peg_k > 0 the fee rises in a downside depeg; with peg_k < 0 it falls.

Main grid: 6 base fees × 8 peg_k × 5 paths = 240 runs.
1. **Raising the fee in depegs loses everywhere.** Every peg_k > 0 cell is below peg_k = 0, wins 0/5 at every base
   fee, by −0.2 to −4.4 pt. That is the "fee income given up" leg of your inequality failing in reverse: protection
   costs more than it saves.
2. **Cutting the fee in depegs (peg_k < 0) adds YB APY, and the gain grows with the size of the cut:**
   - Base 0.60%, peg_k −2: **9.70% vs 8.83%, +0.88 pt, wins 5/5**.
   - Base 0.70 / 0.80 / 0.90%: +0.88 / +1.54 / +1.82 pt, all 5/5.
   - Trades double (65,600 vs 32,600 at 0.60%). In Feb 2026: 24,400 vs 2,700 trades, YB +5.0 pt annualised for that
     month.
   - This is your thesis's "more trades and better rebalancing" leg, working.
3. **But much of that gain is just a lower average fee.** Against a flat fee set to the same time-averaged fee, in the
   zone where no run gets stuck:
   - −0.21 pt (1/5) at base 0.70%, +0.24 pt (3/5) at 0.80%, +0.64 pt (5/5) at 0.90%.
   - So the depeg timing adds a real but small extra only where the fee is too high to begin with.
4. **Lower than peg_k −2 runs into the stuck zone.** At peg_k −3 and beyond, 2–5 of 5 paths get stuck, because the
   fee hits its floor during deep depegs. The apparent extra gains (up to 10.7% mean) are not reliable.
5. **Not robust to realistic trade costs.** At base 0.60% with a per-trade gas cost charged to arbitrageurs:
   - 1 crvUSD per trade: +0.35 pt, 5/5.
   - 5 crvUSD per trade: **−0.46 pt, 1/5**.
   - The baseline charges no gas, which flatters a design whose gain comes from doubling the trade count.
6. **Peg-aware vs peg-unaware fees (Axis A), same book valuation (at par):** peg-aware wins at every base fee: +0.5 to
   +2.1 pt, 4–5 of 5 paths. The team's 1525 change is confirmed as better on the same footing.

## Bottom line on case 3
- **Peg-awareness of the fee:** right, and already live (1525).
- **Raising fees in depegs:** wrong at every setting.
- **Lowering fees in depegs (peg_k ≈ −2):** a possible +0.3 to +0.9 pt YB APY at the current base fee. It is mostly
  equivalent to a slightly lower average fee. It fades with realistic gas costs and cannot go much further without
  making the pool unstable.
- **The study window has no upside depeg,** so the "rare excess fees" leg remains untested.
