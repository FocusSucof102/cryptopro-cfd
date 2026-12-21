# 🌐 ECOSYSTEM ROLES — KONSTYTUCJA PODZIAŁU RÓL (CLOUD-READY)
*Ten plik definiuje ścisłe granice odpowiedzialności niezależnych programów w ekosystemie.*

## 1. Zasada Zero Mieszania (Loose Coupling)
Każdy projekt jest **samodzielnym programem** (docelowo działającym w chmurze jako osobny mikroserwis). Programy NIE współdzielą kodu ani wewnętrznych baz — wymieniają wyłącznie gotowe, zwięzłe komunikaty przez szynę `~/.ecosystem/`.

## 2. Podział Ról i Kanały Komunikacji
1. **₿ MERCURIUS (`:5000` — `~/cryptopro-cfd`)**
   - **Cel główny:** Najbardziej rzetelna metoda predykcji przyszłości rynków w celu zarobku (BitBase Futures / CFD) + kalibracja prawdopodobieństwa (Brier Score) + Paper-Trading 24/7.
   - **Odbiera od GENESIS:** Wyłącznie dyrektywy ryzyka makro (`market_signals_bridge.json`).
   - **Nie zajmuje się:** Podróżami, lotami ani newsami niezwiązanymi z rynkiem.

2. **⚛ GENESIS (`:5090` — `~/genesis_aether_vault`)**
   - **Cel główny:** Hurtownia danych dla przyszłości (wskaźniki wyprzedzające, sezonowość makro, korelacje międzyrynkowe) oraz wywiad globalny i bezpieczeństwo regionów.
   - **Wysyła do MERCURIUS:** Dyrektywy `RISK_ON` / `RISK_OFF`, kalendarz szoków makro (FOMC/CPI/NFP) i anomalie zmienności (`genesis_future_db.json`).
   - **Wysyła do VIATOR:** Ostrzeżenia o zagrożeniach w danym regionie/kraju (pogoda, strajki, alerty bezpieczeństwa — `region_safety_bridge.json`).

3. **✈️ VIATOR / AVIATOR (`:8765` — `~/loty_pro` / `~/viator*`)**
   - **Cel główny:** Wyłącznie wyszukiwanie tanich podróży i błędów taryfowych dla użytkownika (baza wylotów: Wrocław `WRO`, Katowice `KTW`, Poznań `POZ`, Praga `PRG`, Berlin `BER`).
   - **Odbiera od GENESIS:** Tylko status bezpieczeństwa wybranego regionu podróży (`region_safety_bridge.json`).
   - **Posiada własny eksporter kodu:** Zrzut całego kodu Viatora do pliku `.txt` (analogicznie do `caly_projekt.txt` w Mercuriusie).

4. **🏛️ NEXUS (`:5555` — Kokpit Centralny)**
   - **Cel główny:** Lekki ekran statusu łączący stan zdrowia i kluczowe metryki wszystkich niezależnych programów.
