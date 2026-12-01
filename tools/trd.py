"""Temporary Redemption Discount (TRD) of a YieldBasis position, computed the way the contracts compute it.

Definition (docs.yieldbasis.com, "Fundamental Value, Redemption Value, and TRD"; LT.vy):
    TRD = Redemption Value / Fundamental Value - 1
    Redemption Value  = LT.preview_withdraw(shares)
                      = POOL.calc_withdraw_fixed_out(frac * collateral, 0, frac * debt)   (ETH out, crvUSD fixed = debt)
    Fundamental Value = LT.pricePerShare() * shares
                      = frac * AMM.value_oracle().value / p_o,   value = get_x0(p_lp, collateral, debt) / (2L - 1),
                        p_o = price_scale * agg,   p_lp = 2 * virtual_price * sqrt(price_scale) * agg
For a marginal withdrawal (one share) the ratio does not depend on the admin bucket or the staker rebase: both values
scale with the same frac. TRD < 0 is a discount: a withdrawal now returns less than the books say.

calc_withdraw_fixed_out is mirrored from Twocrypto.vy (twocrypto-ng @ invariant-change, _calc_withdraw_fixed_out and
_calc_token_fee, lines 1693-1869 of .tools/tmp/vyper/Twocrypto_invariant-change.vy) in the simulator's floating-point
form (twocrypto.hpp remove_liquidity_fixed_out): stableswap get_y in closed form, NOISE_FEE 1e-5, no rounding units.
The liquidity-operation fee rate is the pool's _fee(xp_new): under YBOraclizedPolicy (cases 1-3) the policy returns
fallback_fee for every liquidity operation; without a policy (case 0) the native mid/out/fee_gamma curve.

Used by tools/trd_batch.py (simulated traces) and tools/onchain_trd.py (validation against the live LT).
"""
from __future__ import annotations

import numpy as np

A_MULT = 10000.0
N = 2.0
NOISE_FEE = 1e-5
LEVERAGE = 2.0
LEV_RATIO = LEVERAGE ** 2 / (2 * LEVERAGE - 1) ** 2  # 4/9, LEVAMM lev_ratio
MARGINAL = 1e-6  # withdrawn fraction of the position: one share of a large market


def get_y(amp: float, x_other: np.ndarray, d: np.ndarray) -> np.ndarray:
    """StableswapMath.get_y for the coin not given (N = 2), floating closed form (stableswap_math.hpp)."""
    ann = amp * N
    c = d * d / (x_other * N) * d * A_MULT / (ann * N)
    b = x_other + d * A_MULT / ann
    q = d - b
    s = np.sqrt(q * q + 4 * c)
    return np.where(q >= 0, (q + s) / 2, 2 * c / (s - q))


def native_fee(xp0: np.ndarray, xp1: np.ndarray, mid: float, out: float, fee_gamma: float) -> np.ndarray:
    """Twocrypto _fee without a policy: mid_fee -> out_fee as the pool becomes imbalanced."""
    s = xp0 + xp1
    b = N ** N * xp0 / s * xp1 / s
    b = fee_gamma * b / (fee_gamma * b + 1 - b)
    return mid * b + out * (1 - b)


def redemption_eth(b0, b1, ps, d, supply, lp, debt_w, amp, liq_fee=None, native=None):
    """calc_withdraw_fixed_out(lp, i=0, amount_i=debt_w): ETH received when the crvUSD leg is fixed to debt_w.
    liq_fee: the policy's liquidity fee rate (fallback_fee); native: (mid, out, fee_gamma) for a pool without policy."""
    b0, b1, ps, d, supply, lp, debt_w = (np.asarray(v, float) for v in (b0, b1, ps, d, supply, lp, debt_w))
    xp0, xp1 = b0, b1 * ps
    dd = lp * d / supply
    xn0 = xp0 - debt_w
    y = get_y(amp, xn0, d - dd)
    a1 = (xp1 - y) / ps  # preliminary ETH amount (before the fee)
    xn1 = y
    fee_rate = native_fee(xn0, xn1, *native) if native is not None else np.full_like(b0, liq_fee)
    fee_rate = np.clip(fee_rate, NOISE_FEE, 1.0)
    # _calc_token_fee: imbalance of the removal against the balances ratio after it (withdrawal basis)
    ratio = (b0 - debt_w) / (b1 - a1)
    s0, s1 = debt_w, a1 * ratio
    S = s0 + s1
    avg = S / N
    sdiff = np.abs(s0 - avg) + np.abs(s1 - avg)
    approx_fee = fee_rate * N / (4 * (N - 1)) * sdiff / S + NOISE_FEE
    dd = dd - dd * approx_fee
    y = get_y(amp, xn0, d - dd)
    return (xp1 - y) / ps


def x0(p_lp, collateral, debt):
    """LEVAMM get_x0 (safe = False)."""
    cv = p_lp * collateral
    disc = np.maximum(cv * cv - 4 * cv * LEV_RATIO * debt, 0.0)
    return (cv + np.sqrt(disc)) / (2 * LEV_RATIO)


def fundamental_eth(p_lp, ps, agg, collateral, debt):
    """LT total value in ETH: value_oracle().value / p_o."""
    return x0(p_lp, collateral, debt) / (2 * LEVERAGE - 1) / (ps * agg)


def trd(b0, b1, ps, d, supply, p_lp, agg, collateral, debt, amp, liq_fee=None, native=None, frac=MARGINAL):
    """TRD of withdrawing `frac` of the position (default: marginal, one share)."""
    collateral, debt = np.asarray(collateral, float), np.asarray(debt, float)
    rv = redemption_eth(b0, b1, ps, d, supply, frac * collateral, frac * debt, amp, liq_fee, native)
    fv = frac * fundamental_eth(np.asarray(p_lp, float), np.asarray(ps, float), np.asarray(agg, float),
                                collateral, debt)
    return rv / fv - 1


def trd_from_trace(s: dict[str, np.ndarray], amp: float, liq_fee=None, native=None, frac=MARGINAL,
                   agg: np.ndarray | float | None = None) -> np.ndarray:
    """TRD per trace row (fields token0/1, price_scale, D, total_supply, vp, yb_collateral_lp, yb_debt and, unless
    `agg` is given, yb_stable_aggregator). LT reads its crvUSD aggregator whatever the pool policy, so for runs whose
    harness valued the book at crvUSD = 1 (case 1) pass the tape's aggregator; agg = 1 gives the peg-neutral TRD."""
    a = s["yb_stable_aggregator"] if agg is None else np.broadcast_to(np.asarray(agg, float), s["vp"].shape)
    p_lp = 2 * s["vp"] * np.sqrt(s["price_scale"]) * a  # CryptopoolLPOracle.price()
    return trd(s["token0"], s["token1"], s["price_scale"], s["D"], s["total_supply"], p_lp, a,
               s["yb_collateral_lp"], s["yb_debt"], amp, liq_fee, native, frac)
