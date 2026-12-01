"""Risk and market-microstructure utilities for the live scanner."""

import math
from statistics import mean


def _finite_series(values, name, minimum_length):
    """Converts a numeric sequence to finite floats and enforces its minimum length."""
    try:
        result = [float(value) for value in values]
    except (TypeError, ValueError) as err:
        raise ValueError(f"{name} must contain numeric values") from err
    if len(result) < minimum_length:
        raise ValueError(f"{name} must contain at least {minimum_length} values")
    if not all(math.isfinite(value) for value in result):
        raise ValueError(f"{name} must contain only finite values")
    return result


def _pearson_corr(left, right):
    """Returns Pearson correlation, using zero when either series has no variance."""
    if len(left) != len(right) or not left:
        return 0.0
    left_mean = mean(left)
    right_mean = mean(right)
    covariance = sum(
        (left_value - left_mean) * (right_value - right_mean)
        for left_value, right_value in zip(left, right)
    )
    left_variance = sum((value - left_mean) ** 2 for value in left)
    right_variance = sum((value - right_mean) ** 2 for value in right)
    denominator = math.sqrt(left_variance * right_variance)
    if denominator == 0.0:
        return 0.0
    return max(-1.0, min(1.0, covariance / denominator))


def calc_vpin_toxicity(volumes_buy, volumes_sell):
    """Calculates volume-weighted order-flow imbalance and its toxicity penalty."""
    buy = _finite_series(volumes_buy, "volumes_buy", 1)
    sell = _finite_series(volumes_sell, "volumes_sell", 1)
    if len(buy) != len(sell):
        raise ValueError("Buy and sell volume buckets must have equal lengths")
    if any(value < 0.0 for value in buy + sell):
        raise ValueError("Volume buckets must not be negative")

    total_volume = sum(buy) + sum(sell)
    vpin = sum(abs(buy_volume - sell_volume) for buy_volume, sell_volume in zip(buy, sell))
    vpin = max(0.0, min(1.0, vpin / total_volume)) if total_volume else 0.0
    toxic = vpin > 0.72
    penalty_pct = max(0.0, (vpin - 0.72) * 100.0)
    return {
        "vpin": round(vpin, 6),
        "toxic": toxic,
        "penalty_pct": round(penalty_pct, 4),
    }


def check_orderbook_slippage(orderbook_depth_usdt, position_size_usdt, max_slippage_pct=0.25):
    """Estimates position slippage from quoted USDT depth and checks its configured limit."""
    depth = float(orderbook_depth_usdt)
    position_size = float(position_size_usdt)
    slippage_limit = float(max_slippage_pct)
    if not all(math.isfinite(value) for value in (depth, position_size, slippage_limit)):
        raise ValueError("Order-book depth, position size, and slippage limit must be finite")
    if depth < 0.0 or position_size < 0.0 or slippage_limit < 0.0:
        raise ValueError("Order-book depth, position size, and slippage limit must not be negative")

    if position_size == 0.0:
        estimate = 0.0
        reason = "Position size is zero."
    elif depth == 0.0:
        estimate = 100.0
        reason = "No quoted order-book depth is available."
    else:
        estimate = position_size / depth * 100.0
        reason = (
            "Estimated slippage is within the configured limit."
            if estimate <= slippage_limit
            else "Estimated slippage exceeds the configured limit."
        )
    allowed = estimate <= slippage_limit
    return {
        "allowed": allowed,
        "est_slippage_pct": round(estimate, 6),
        "reason": reason,
    }


def detect_lead_lag_decoupling(btc_returns_15m, alt_returns_15m):
    """Measures aligned and one-bar lead/lag correlation and rewards independent alt strength."""
    btc_returns = _finite_series(btc_returns_15m, "btc_returns_15m", 2)
    alt_returns = _finite_series(alt_returns_15m, "alt_returns_15m", 2)
    if len(btc_returns) != len(alt_returns):
        raise ValueError("BTC and altcoin return series must have equal lengths")

    corr = _pearson_corr(btc_returns, alt_returns)
    lag_correlations = []
    if len(btc_returns) > 2:
        lag_correlations.append(_pearson_corr(btc_returns[:-1], alt_returns[1:]))
        lag_correlations.append(_pearson_corr(alt_returns[:-1], btc_returns[1:]))
    correlations = [corr] + lag_correlations
    has_alt_movement = any(value != 0.0 for value in alt_returns)
    decoupled = has_alt_movement and all(abs(value) < 0.3 for value in correlations)
    relative_strength = mean(abs(value) for value in alt_returns) - mean(
        abs(value) for value in btc_returns
    )
    alpha_bonus = min(5.0, max(0.0, relative_strength * 100.0)) if decoupled else 0.0
    return {
        "corr": round(corr, 6),
        "decoupled": decoupled,
        "alpha_bonus": round(alpha_bonus, 4),
    }


def calc_fractional_kelly(win_prob, rr_ratio, fraction=0.25, fee_r=0.07):
    """Calculates a fee-adjusted fractional-Kelly stake multiplier within safe bounds."""
    probability = float(win_prob)
    reward_r = float(rr_ratio)
    kelly_fraction = float(fraction)
    fee = float(fee_r)
    if not all(math.isfinite(value) for value in (probability, reward_r, kelly_fraction, fee)):
        raise ValueError("Kelly inputs must be finite")
    if probability > 1.0:
        probability /= 100.0
    if not 0.0 <= probability <= 1.0:
        raise ValueError("win_prob must be between 0 and 1 or 0 and 100")
    if reward_r <= 0.0 or not 0.0 <= kelly_fraction <= 1.0 or fee < 0.0:
        raise ValueError("rr_ratio must be positive, fraction in [0, 1], and fee_r non-negative")

    net_reward = reward_r - fee
    net_loss = 1.0 + fee
    if net_reward <= 0.0:
        return 0.5
    full_kelly = probability / net_loss - (1.0 - probability) / net_reward
    fractional_kelly = max(0.0, full_kelly) * kelly_fraction
    return round(max(0.5, min(1.35, 1.0 + 2.0 * fractional_kelly)), 4)
