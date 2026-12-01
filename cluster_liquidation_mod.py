"""Portfolio cluster-risk checks and approximate liquidation-magnet estimates."""

import math

CLUSTER_BY_BASE = {
    "BTC": "MAJORS", "ETH": "MAJORS", "BNB": "MAJORS", "XRP": "MAJORS",
    "SOL": "MAJORS", "DOGE": "MEME", "SHIB": "MEME", "PEPE": "MEME",
    "BONK": "MEME", "FLOKI": "MEME", "WIF": "MEME", "BOME": "MEME",
    "FET": "AI", "TAO": "AI", "RENDER": "AI", "WLD": "AI",
    "ARKM": "AI", "VIRTUAL": "AI", "AI16Z": "AI", "NEAR": "L1_ALT",
    "AVAX": "L1_ALT", "ADA": "L1_ALT", "DOT": "L1_ALT", "SUI": "L1_ALT",
    "APT": "L1_ALT", "SEI": "L1_ALT", "ATOM": "L1_ALT", "INJ": "L1_ALT",
    "ARB": "L1_ALT", "OP": "L1_ALT",
}


def _base_and_cluster(symbol):
    """Normalizes a contract symbol and maps its base asset to a risk cluster."""
    normalized = str(symbol or "").upper().replace("/", "").replace(":", "")
    for quote in ("USDT", "USDC", "USD"):
        if normalized.endswith(quote):
            normalized = normalized[:-len(quote)]
            break
    cluster = CLUSTER_BY_BASE.get(normalized, "L1_ALT")
    return normalized, cluster


def check_cluster_risk_cap(symbol, open_positions, max_cluster_risk=1.50, max_total_risk=3.00):
    """Checks cluster and portfolio risk; callers may include a proposed trade in open_positions."""
    cluster_limit = float(max_cluster_risk)
    total_limit = float(max_total_risk)
    if not all(math.isfinite(value) and value >= 0.0 for value in (cluster_limit, total_limit)):
        raise ValueError("Risk limits must be finite and non-negative")
    if open_positions is None:
        raise TypeError("open_positions must be an iterable of position dictionaries")

    _, target_cluster = _base_and_cluster(symbol)
    cluster_used = 0.0
    total_used = 0.0
    for position in open_positions:
        if not isinstance(position, dict):
            continue
        if (
            str(position.get("status", "")).upper() in ("CLOSED", "CLOSE", "DONE", "CLOSED_FINAL")
            or position.get("closed_final") is True
        ):
            continue
        tracked_as = position.get("tracked_as")
        if tracked_as and str(tracked_as).upper() != "OBSTAWIONE":
            continue
        raw_risk = position.get("risk_usdt", position.get("risk", 0.0))
        risk = float(raw_risk or 0.0)
        if not math.isfinite(risk) or risk < 0.0:
            raise ValueError("Position risk must be finite and non-negative")
        if risk == 0.0:
            continue
        total_used += risk
        _, position_cluster = _base_and_cluster(position.get("symbol", ""))
        if position_cluster == target_cluster:
            cluster_used += risk

    allowed = cluster_used <= cluster_limit and total_used <= total_limit
    if cluster_used > cluster_limit:
        reason = (
            f"{target_cluster} cluster risk ${cluster_used:.2f} exceeds "
            f"the ${cluster_limit:.2f} cap."
        )
    elif total_used > total_limit:
        reason = f"Total risk ${total_used:.2f} exceeds the ${total_limit:.2f} cap."
    else:
        reason = (
            f"{target_cluster} cluster risk ${cluster_used:.2f}/${cluster_limit:.2f}; "
            f"total risk ${total_used:.2f}/${total_limit:.2f}."
        )
    return {
        "allowed": allowed,
        "cluster": target_cluster,
        "cluster_used": round(cluster_used, 4),
        "reason": reason,
    }


def calc_liquidation_magnet(price, high_24h, low_24h, funding_rate, oi_change_pct=0.0):
    """Estimates a nearby 20x/50x liquidation level and directional pull score."""
    current_price = float(price)
    high = float(high_24h)
    low = float(low_24h)
    funding = float(funding_rate)
    oi_change = float(oi_change_pct)
    values = (current_price, high, low, funding, oi_change)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Liquidation-magnet inputs must be finite")
    if current_price <= 0.0 or low <= 0.0 or high < low:
        raise ValueError("Prices must be positive and high_24h must not be below low_24h")

    magnet_side = "NONE"
    magnet_price = current_price
    range_width = high - low
    range_position = (current_price - low) / range_width if range_width > 0.0 else 0.5
    if funding >= 0.0001:
        magnet_side = "LONG_LIQ"
    elif funding <= -0.0001:
        magnet_side = "SHORT_LIQ"
    elif range_position <= 0.2:
        magnet_side = "LONG_LIQ"
    elif range_position >= 0.8:
        magnet_side = "SHORT_LIQ"

    if magnet_side == "LONG_LIQ":
        nearby_extreme = low
        liquidation_levels = [current_price * (1.0 - 1.0 / leverage) for leverage in (20.0, 50.0)]
    elif magnet_side == "SHORT_LIQ":
        nearby_extreme = high
        liquidation_levels = [current_price * (1.0 + 1.0 / leverage) for leverage in (20.0, 50.0)]
    else:
        return {
            "magnet_price": round(current_price, 8),
            "magnet_side": magnet_side,
            "pull_score": 0.0,
        }
    magnet_price = min(liquidation_levels, key=lambda level: abs(level - nearby_extreme))

    funding_pressure = min(45.0, abs(funding) * 45000.0)
    oi_pressure = min(30.0, max(0.0, oi_change) * 1.5)
    if range_width > 0.0:
        extreme_distance = abs(current_price - nearby_extreme) / range_width
        range_pressure = max(0.0, 25.0 * (1.0 - extreme_distance))
    else:
        range_pressure = 0.0
    pull_score = min(100.0, funding_pressure + oi_pressure + range_pressure)
    return {
        "magnet_price": round(magnet_price, 8),
        "magnet_side": magnet_side,
        "pull_score": round(pull_score, 4),
    }
