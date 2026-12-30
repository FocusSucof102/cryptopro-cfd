"""Detektor odbić Pullback EMA21 dla rynku konsolidacji (CHOP_RANGE) i trendów wtórnych."""

def _ema(vals, period):
    """Oblicza wykładniczą średnią kroczącą EMA dla podanej serii cen."""
    if not vals:
        return 0.0
    k = 2.0 / (period + 1.0)
    e = float(vals[0])
    for v in vals[1:]:
        e = float(v) * k + e * (1.0 - k)
    return e

def detect_ema21_pullback(kl_1h, kl_4h, atr_val, btc_dir=0):
    """Wykrywa czyste odbicie od EMA21 na interwale 1H zgodne z kierunkiem 4H."""
    if not kl_1h or not kl_4h or atr_val <= 0:
        return None
    c1, h1, l1, o1 = [float(x) for x in kl_1h["c"]], [float(x) for x in kl_1h["h"]], [float(x) for x in kl_1h["l"]], [float(x) for x in kl_1h["o"]]
    c4 = [float(x) for x in kl_4h["c"]]
    if len(c1) < 30 or len(c4) < 25:
        return None

    ema21_1h = _ema(c1[-30:], 21)
    ema50_4h = _ema(c4[-50:], 50)
    price = c1[-1]
    prev_low, prev_high = min(l1[-2:]), max(h1[-2:])

    # LONG Pullback: 4H powyżej EMA50, cena na 1H dotknęła EMA21 i zamyka się powyżej niej świecą wzrostową
    if c4[-1] > ema50_4h and btc_dir >= 0:
        if prev_low <= ema21_1h * 1.003 and price > ema21_1h and price > o1[-1]:
            sl = round(min(prev_low, ema21_1h) - 1.25 * atr_val, 6)
            dist = abs(price - sl)
            return {
                "side": "LONG", "entry": price, "stop": sl,
                "tp": [round(price + dist * m, 6) for m in (0.85, 1.6, 2.6)],
                "bonus_prob": 6, "tag": "PULLBACK_EMA21_LONG"
            }

    # SHORT Pullback: 4H poniżej EMA50, cena na 1H odbiła od oporu EMA21 w dół
    if c4[-1] < ema50_4h and btc_dir <= 0:
        if prev_high >= ema21_1h * 0.997 and price < ema21_1h and price < o1[-1]:
            sl = round(max(prev_high, ema21_1h) + 1.25 * atr_val, 6)
            dist = abs(sl - price)
            return {
                "side": "SHORT", "entry": price, "stop": sl,
                "tp": [round(price - dist * m, 6) for m in (0.85, 1.6, 2.6)],
                "bonus_prob": 6, "tag": "PULLBACK_EMA21_SHORT"
            }
    return None


