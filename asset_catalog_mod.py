"""Asset Classifier & TradFi Catalog: separates 24/7 crypto from categorized commodities, indices/ETFs, tech/AI stocks and crypto-equities with Polish descriptions."""
import json
import os
from datetime import datetime

TRADFI_CATALOG = {
    "XAUUSDT": ("SUROWCE & METALE", "Zloto Spot (XAU)"),
    "XAUTUSDT": ("SUROWCE & METALE", "Tether Gold (Zloto)"),
    "PAXGUSDT": ("SUROWCE & METALE", "PAX Gold (Zloto)"),
    "XAGUSDT": ("SUROWCE & METALE", "Srebro Spot (XAG)"),
    "XPTUSDT": ("SUROWCE & METALE", "Platyna Spot"),
    "XPDUSDT": ("SUROWCE & METALE", "Pallad Spot"),
    "COPPERUSDT": ("SUROWCE & METALE", "Miedz (Copper)"),
    "CLUSDT": ("SUROWCE & METALE", "Ropa WTI Crude"),
    "BZUSDT": ("SUROWCE & METALE", "Ropa Brent"),
    "NDX100USDT": ("INDEKSY & ETF-Y", "Indeks Nasdaq 100"),
    "SP500USDT": ("INDEKSY & ETF-Y", "Indeks S&P 500"),
    "QQQUSDT": ("INDEKSY & ETF-Y", "ETF Invesco QQQ (Nasdaq)"),
    "TQQQUSDT": ("INDEKSY & ETF-Y", "ETF Nasdaq 3x Long"),
    "SQQQUSDT": ("INDEKSY & ETF-Y", "ETF Nasdaq 3x Short"),
    "SPYUSDT": ("INDEKSY & ETF-Y", "ETF SPDR S&P 500"),
    "EWYUSDT": ("INDEKSY & ETF-Y", "ETF Korea Pld. (MSCI)"),
    "KORUUSDT": ("INDEKSY & ETF-Y", "ETF Korea 3x Bull"),
    "SOXXUSDT": ("TECH & AI (AKCJE)", "iShares Semiconductor ETF"),
    "SOXLUSDT": ("INDEKSY & ETF-Y", "ETF Polprzewodniki 3x Long"),
    "SOXSUSDT": ("INDEKSY & ETF-Y", "ETF Polprzewodniki 3x Short"),
    "UVXYUSDT": ("INDEKSY & ETF-Y", "Indeks Zmiennosci VIX 1.5x"),
    "QLDUSDT": ("INDEKSY & ETF-Y", "ETF Nasdaq 2x Long"),
    "CSOPSK2LHKDUSDT": ("INDEKSY & ETF-Y", "ETF SK Hynix 2x (HKD)"),
    "CSOPSS2LHKDUSDT": ("INDEKSY & ETF-Y", "ETF Samsung 2x (HKD)"),
    "TSMUSDT": ("TECH & AI (AKCJE)", "TSMC (Polprzewodniki)"),
    "DRAMUSDT": ("INDEKSY & ETF-Y", "Indeks Pamieci DRAM"),
        "AVGOUSDT": ("TECH & AI (AKCJE)", "Broadcom Inc. (Chipy AI)"),
    "ARMUSDT": ("TECH & AI (AKCJE)", "Arm Holdings (Architektura CPU)"),
    "MUUUSDT": ("TECH & AI (AKCJE)", "Direxion Micron 2x Long ETF"),
    "COHRUSDT": ("TECH & AI (AKCJE)", "Coherent Corp. (Lasery / Optyka)"),
    "OUSDT": ("KRYPTO-SPOLKI & INNE", "Realty Income Corp. (REIT)"),
    "NVDAUSDT": ("TECH & AI (AKCJE)", "NVIDIA Corp. (GPU / AI)"),
    "OPENAIUSDT": ("TECH & AI (AKCJE)", "OpenAI (Pre-IPO AI)"),
    "MSFTUSDT": ("TECH & AI (AKCJE)", "Microsoft Corp."),
    "GOOGLUSDT": ("TECH & AI (AKCJE)", "Alphabet / Google"),
    "METAUSDT": ("TECH & AI (AKCJE)", "Meta Platforms"),
    "AMZNUSDT": ("TECH & AI (AKCJE)", "Amazon.com"),
    "AMDUSDT": ("TECH & AI (AKCJE)", "AMD (Procesory / AI)"),
    "INTCUSDT": ("TECH & AI (AKCJE)", "Intel Corp."),
    "ASMLUSDT": ("TECH & AI (AKCJE)", "ASML Holding (Litografia)"),
    "SKHYNIXUSDT": ("TECH & AI (AKCJE)", "SK Hynix (Pamieci HBM)"),
    "SKHYUSDT": ("TECH & AI (AKCJE)", "SK Hynix ADR"),
    "SAMSUNGUSDT": ("TECH & AI (AKCJE)", "Samsung Electronics"),
    "SNDKUSDT": ("TECH & AI (AKCJE)", "SanDisk / Flash"),
    "PLTRUSDT": ("TECH & AI (AKCJE)", "Palantir Technologies (AI)"),
    "CRWDUSDT": ("TECH & AI (AKCJE)", "CrowdStrike (Cyberbezp.)"),
    "PANWUSDT": ("TECH & AI (AKCJE)", "Palo Alto Networks"),
    "MRVLUSDT": ("TECH & AI (AKCJE)", "Marvell Technology"),
    "MUUSDT": ("TECH & AI (AKCJE)", "Micron Technology"),
    "AMATUSDT": ("TECH & AI (AKCJE)", "Applied Materials"),
    "QCOMUSDT": ("TECH & AI (AKCJE)", "Qualcomm"),
    "DELLUSDT": ("TECH & AI (AKCJE)", "Dell Technologies"),
    "NETUSDT": ("TECH & AI (AKCJE)", "Cloudflare"),
    "FTNTUSDT": ("TECH & AI (AKCJE)", "Fortinet"),
    "OKTAUSDT": ("TECH & AI (AKCJE)", "Okta Identity"),
    "CRMUSDT": ("TECH & AI (AKCJE)", "Salesforce CRM"),
    "IONQUSDT": ("TECH & AI (AKCJE)", "IonQ (Komputery Kwantowe)"),
    "RGTIUSDT": ("TECH & AI (AKCJE)", "Rigetti (Komputery Kwantowe)"),
    "NBISUSDT": ("TECH & AI (AKCJE)", "Nebius Group (AI Cloud)"),
    "CRWVUSDT": ("TECH & AI (AKCJE)", "CoreWeave (AI GPU Cloud)"),
    "SMCIUSDT": ("TECH & AI (AKCJE)", "Super Micro Computer"),
    "MSTRUSDT": ("KRYPTO-SPOLKI & INNE", "MicroStrategy (Skarbiec BTC)"),
    "MSTUUSDT": ("KRYPTO-SPOLKI & INNE", "MicroStrategy 2x Long"),
    "COINUSDT": ("KRYPTO-SPOLKI & INNE", "Coinbase Global"),
    "HOODUSDT": ("KRYPTO-SPOLKI & INNE", "Robinhood Markets"),
    "CRCLUSDT": ("KRYPTO-SPOLKI & INNE", "Circle (Emitent USDC)"),
    "BMNRUSDT": ("KRYPTO-SPOLKI & INNE", "Bitmine Immersion"),
    "BITOUSDT": ("KRYPTO-SPOLKI & INNE", "ProShares Bitcoin ETF"),
    "IBITUSDT": ("KRYPTO-SPOLKI & INNE", "BlackRock Bitcoin ETF"),
    "TSLAUSDT": ("KRYPTO-SPOLKI & INNE", "Tesla Inc. (EV / AI)"),
    "TSLLUSDT": ("KRYPTO-SPOLKI & INNE", "Tesla 2x Long"),
    "SPCXBUSDT": ("KRYPTO-SPOLKI & INNE", "SpaceX BitBase (Kosmos)"),
    "SPCXUSDT": ("KRYPTO-SPOLKI & INNE", "SpaceX (Kosmos / Starlink)"),
    "ASTSUSDT": ("KRYPTO-SPOLKI & INNE", "AST SpaceMobile"),
    "BABAUSDT": ("KRYPTO-SPOLKI & INNE", "Alibaba Group"),
    "NIOUSDT": ("KRYPTO-SPOLKI & INNE", "NIO Inc. (EV)"),
    "HYUNDAIUSDT": ("KRYPTO-SPOLKI & INNE", "Hyundai Motor"),
    "BRKBUSDT": ("KRYPTO-SPOLKI & INNE", "Berkshire Hathaway B"),
    "UNHUSDT": ("KRYPTO-SPOLKI & INNE", "UnitedHealth Group"),
    "USDBRLUSDT": ("KRYPTO-SPOLKI & INNE", "Para Walutowa USD/BRL"),
    "AAPLUSDT": ("TECH & AI (AKCJE)", "Apple Inc."),
    "AAPUUSDT": ("TECH & AI (AKCJE)", "Direxion Apple 2x Long ETF"),
    "MRNAUSDT": ("KRYPTO-SPOLKI & INNE", "Moderna Inc. (Biotech)"),
    "MVLLUSDT": ("TECH & AI (AKCJE)", "Marvell Technology 2x"),
    "NATGASUSDT": ("SUROWCE & METALE", "Gaz Ziemny (Natural Gas)"),
}

_NON_CRYPTO_HINTS = ("STOCK", "HKD", "2L", "3L", "3S", "ETF", "INDEX", "NDX", "SP500", "XAU", "XAG", "XPT", "XPD")

def classify_symbol(sym):
    """Returns (is_crypto, category_name, polish_description) for any Bitget symbol."""
    s = str(sym or "").upper().strip()
    if s in TRADFI_CATALOG:
        cat, desc = TRADFI_CATALOG[s]
        return False, cat, desc
    if any(h in s for h in _NON_CRYPTO_HINTS):
        return False, "POZOSTALE AKTYWA / ETF", f"Kontrakt TradFi ({s.replace('USDT', '')})"
    return True, "KRYPTO 24/7", f"Kryptowaluta {s.replace('USDT', '')}"

def save_tradfi_categorized_snapshot(tradfi_items):
    """Saves categorized TradFi/Commodities/Stocks overview to tradfi_markets_xray.json and ecosystem bridge."""
    try:
        grouped = {}
        for item in tradfi_items:
            cat = item.get("category", "POZOSTALE")
            grouped.setdefault(cat, []).append(item)
        payload = {
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_tradfi": len(tradfi_items),
            "categories": grouped,
        }
        tmp = "tradfi_markets_xray.json.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        os.replace(tmp, "tradfi_markets_xray.json")
        eco_dir = os.path.expanduser("~/.ecosystem")
        if os.path.isdir(eco_dir):
            ep = os.path.join(eco_dir, "tradfi_macro_pulse.json")
            with open(ep + ".tmp", "w", encoding="utf-8") as ef:
                json.dump(payload, ef, indent=2, ensure_ascii=False)
            os.replace(ep + ".tmp", ep)
    except Exception:
        pass

def format_tradfi_telegram_block():
    """Formats a compact categorized summary of TradFi/Commodities/Stocks for Telegram."""
    if not os.path.exists("tradfi_markets_xray.json"):
        return ""
    try:
        data = json.load(open("tradfi_markets_xray.json", encoding="utf-8"))
        cats = data.get("categories", {})
        if not cats:
            return ""
        lines = ["\n🏛️ POZOSTALE RYNKI (MAKRO / AKCJE / SUROWCE):"]
        order = ["SUROWCE & METALE", "INDEKSY & ETF-Y", "TECH & AI (AKCJE)", "KRYPTO-SPOLKI & INNE", "POZOSTALE AKTYWA / ETF"]
        for c in order:
            rows = cats.get(c, [])
            if not rows:
                continue
            lines.append(f"📂 {c} ({len(rows)}):")
            for r in rows[:3]:
                s = r.get("symbol", "").replace("USDT", "")
                desc = r.get("desc", "")
                pr = r.get("price", 0)
                lines.append(f"  • {s} ({desc}): {pr}")
        return "\n".join(lines)
    except Exception:
        return ""


