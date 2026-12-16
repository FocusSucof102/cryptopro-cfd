# 🧭 PROJECT_MASTER.md — SINGLE SOURCE OF TRUTH (CRYPTO PRO CFD)
*Ostatnia pełna aktualizacja: 2026-11-26 | Architektura: 2.0 PRO+ Enterprise*

---

## 🎯 1. CEL GŁÓWNY I PROFIL BIZNESOWY
- **Cel:** W pełni autonomiczny, wysoce precyzyjny system analityczno-egzekucyjny pod handel kontraktami **BitBase Futures / CFD** oparty na płynnych danych z **Bitget USDT-Futures** (pary z obrotem 24h co najmniej 15M USDT).
- **Optymalizacja zysku:** Maksymalizacja stopy zwrotu netto w `R` po bezwzględnym odliczeniu realnego kosztu transakcyjnego: **`-0.07R` na każdą transakcję** (prowizja giełdowa + poślizg cenowy / spread).
- **Zarządzanie kapitałem:** Ogólne moduły ryzyka zachowują bazowe `1.0%` na transakcję; osobny plan BitBase w `planner_mod.py` liczy `1.5%` skonfigurowanego kapitału, bezpieczną dźwignię i margin. Żaden plan nie wysyła zleceń na giełdę. Bezpiecznik **Safe-Lock** odcina sygnały poniżej PLATINUM (>= 68%) przy obsuwie kapitału `>= 6%`.
- **Nadrzędna zasada inżynieryjna:** `PROJECT_MASTER.md` stanowi jedyne i wyłączne źródło prawdy (Single Source of Truth) o stanie projektu, badaniach, architekturze i zadaniach.

---

## 🏛️ 2. ARCHITEKTURA SYSTEMU I AKTYWNE MODUŁY
System zbudowany jest z wyspecjalizowanych modułów współpracujących pod nadzorem skryptu-dyrygenta:

| Moduł | Rola i odpowiedzialność w systemie |
| :--- | :--- |
| **`orchestrator.py`** | Nadrzędny dyrygent cyklu pracy: auto-naprawa, QA smart_verify, risk guard, audyt 1m, testy walk-forward/time-decay, sync. |
| **`crypto_pro.py`** | Główny silnik skanera, pętle w tle (Live CFD, Fast Guardian 60s, Sync 5m, Healthcheck), obsługa Telegrama. |
| **`alpha_pro_mod.py`** | Skaner par TOP-60/100, twarda czarna lista stablecoinów (`STABLECOIN_BLACKLIST`), filtry anomalii wolumenu i świec. |
| **`planner_mod.py`** | Ogólny planner oraz osobny kalkulator BitBase z SL ATR, TP 0.75R/1.5R/2.5R, ryzykiem 1.5%, dźwignią i marginem. |
| **`risk_guard_mod.py`** | Kalkulator depozytu (kapitał 200 USDT, ryzyko 1%, max DD 6%), Safe-Lock (blokada przy DD > 6%), ochrona marginu. |
| **`time_decay_mod.py`** | Krzywa przeżywalności pozycji (Survival Curve), wykrywanie degradacji zysku po czasie i reguła `TIME_DECAY_EXIT`. |
| **`smart_verify.py`** | Bramka jakości QA 5.0 PRO+: AST Scope-Guard, Docstring-Guard, Call-Guard, DevSecOps (ochrona tokenów), autotesty. |
| **`auto_repair_mod.py`** | Pętla samoleczenia: autokorekta wcięć, brakujących importów, naprawa uszkodzonych plików JSON i blokad Git. |
| **`ai_evolution_agent.py`** | Autonomiczny agent ewolucyjny: fallback modeli Gemini (`gemini-2.5-flash`, `gemini-2.5-flash-lite`, `gemini-2.0-flash`), retry 404/503. |
| **`smart_sl_mod.py`** | Dynamiczny Stop Loss: Break-Even `+0.35R` po osiągnięciu `+1.1R` zysku, trailing ATR, ochrona zysku. |
| **`meta_brain_mod.py`** | Adaptacyjne wagi neuronowe dla sygnałów (Orderflow, KNN, Lead-Lag, Regime, Red-Team, Quantum, Nash, Entropy). |
| **`nzt_cortex_mod.py`** | NZT-48 Cortex: uczenie kontrfaktyczne z odrzuconych hipotez i optymalizacja bramki decyzyjnej. |
| **`future_quantum_mod.py`**| Entropia Shannona (miękka waga punktowa) oraz twardy filtr manipulacji Whale Iceberg & Red-Team AI. |
| **`quantum_nash_mod.py`** | Teoria gier mikrostruktury: detektor polowań na zlecenia (Nash Predator Trap) i interferencja poziomów. |
| **`sniper_doctor_mod.py`** | Filtr Sniper BTC (zgodność z reżimem EMA200 1H) oraz odrzucanie knotów manipulacyjnych > 45%. |
| **`inst_orderflow_mod.py`** | Detekcja ścian zleceń przed TP1 (Orderbook Imbalance) oraz kalendarz publikacji makroekonomicznych USA. |
| **`contract_audit_mod.py`**| Audyt smart-kontraktów przez DexScreener i GoPlus Security (zabezpieczenie przed pustą odpowiedzią API). |
| **`walk_forward_mod.py`** | Rygorystyczny sędzia statystyczny: Purged Walk-Forward (70/30) oraz Monte Carlo Stress Test (100 permutacji, próg >= 85%). |
| **`web_ui_mod.py`** | Nowoczesny pulpit operatorski w przeglądarce (`/`, `/api/web_full_state`, `/api/save_risk`, audytor, skanery). |
| **`watchdog_mod.py`** | Monitor procesów 24/7 z rejestracją heartbeatów i automatycznym restartem zawieszonych pętli. |

---

## 🗄️ 3. MAPA KATALOGU ARCHIWUM (`archive/`)
Wszystkie starsze skrypty oraz rozproszone pliki dokumentacji zostały bezpiecznie przeniesione do katalogu `archive/` bez utraty danych historycznych:

### 📦 `archive/legacy_code/`
- **`collector.py`** — Pierwotny jednoplatformowy skrypt zbierający świece z Binance Futures i kalkulujący proste pozycje symulowane.
- **`scanner.py`** — Konsolowy skaner terminalowy z renderowaniem tabel tekstowych ANSI i pierwszymi alertami Telegrama.
- **`system.py`** — Zintegrowany prototyp łączący dawny backtest 30k świec z pierwszym monitorem Live i prostym fundingiem.
- **`dashboard.py`** — Pierwsza wersja interfejsu Flask i prosty bot Telegrama z wykresami QuickChart.
- **`backtest.py`** — Wczesny silnik symulacji historycznej na świecach 1H z pierwszym modelem prowizji i poślizgów.

### 📄 `archive/legacy_docs/`
- **`MASTER_HANDOFF_AI.txt`** — Notatki przekazania stanu sesji z 21.11.2026 (wyniki badań chmurowych, obostrzenia środowiska).
- **`AI_SESSION_STATE.md`** — Pierwotny rejestr badań Walk-Forward i Monte Carlo (warianty TP/SL, Pakt Obostrzeń).
- **`EVOLUTION_JOURNAL.md`** — Wczesny dziennik wywołań API Gemini zawierający kody błędów 404/503 wymagające fallbacku modeli.

---

## 🧪 4. SYNTEZA BADAŃ NAUKOWYCH I WYNIKÓW EMPIRYCZNYCH

### A. Egzaminy Walk-Forward & Monte Carlo (Próbka 6200 świec 15m, 31 par):
1. **Badanie A (Ślepy trend EMA20 > EMA50 bez AI):**
   - Wynik OOS: **`-24.75R`** | WR: `21.8%` | Monte Carlo: `0.0% pass` -> **KRYTYCZNIE OBLANY**.
2. **Badanie B (Trend + Sniper BTC + Moduły AI + stary BE +0.12R):**
   - Wynik OOS: **`-3.23R`** | WR: `52.4%` | Monte Carlo: `1.0% pass` -> **OBLANY** (BE +0.12R po prowizji -0.07R daje zaledwie +0.05R i nie kryje strat -1.07R).
3. **Badanie C (Zwycięzca Produkcyjny: Poziom 48H + Sniper BTC + Moduły AI + BE +0.35R po +1.1R):**
   - Wynik OOS: **`+4.47R` NETTO po prowizji** | WR: `66.7%` | Monte Carlo: **`96.0% pass`** | Max DD: `3.55R` -> **ZALICZONY**.
4. **Badanie D (Izolacja Modułów Mikrostruktury):**
   - **Whale Iceberg & Red-Team AI:** Przepuszcza 100% dobrych wejść (`OOS +1.93R`, `MC 100% pass`) -> **TWARDY FILTR WETO**.
   - **Nash Predator Trap:** Przepuszcza 100% dobrych wejść (`OOS +1.93R`, `MC 100% pass`) -> **TWARDY FILTR WETO**.
   - **Shannon Entropy:** Jako twardy bloker odrzucał aż 87.5% wejść -> **ZMIENIONY NA MIĘKKĄ WAGĘ W META-BRAIN (+4 / -5 pkt)**.

### B. Wnioski ze Sprintu 24H i Wdrożone Usprawnienia:
- **Fallback modeli AI:** Gemini API wymaga elastycznej ścieżki `gemini-2.5-flash` -> `gemini-2.5-flash-lite` -> `gemini-2.0-flash` z 3 próbami backoff przy błędach 404/503.
- **Twardy filtr Stablecoinów:** Wyeliminowanie par syntetycznych/stable (`BFUSD`, `USDC`, `USD1`, `RLUSD`, `FDUSD`, `DAI`, `TUSD`, `USDE`, `USDD`, `PYUSD`, `EURC`), które zanieczyszczały skany brakiem zmienności.
- **Sesja Londyńska (08:00–13:00):** Okres wysokiej manipulacji i polowań na płynność -> zaostrzenie progu o `+10 pkt` oraz wymóg zgodności z `EMA200 1H`.
- **Zabezpieczenie JSON API:** Pełna ochrona przed pustymi odpowiedziami API DexScreener/GoPlus zapobiega awariom `Expecting value: line 1 column 1`.
- **Risk Guard & Safe-Lock:** Wymuszenie dyscypliny depozytowej (kapitał 200 USDT, max ryzyko 1%, obcięcie sygnałów poniżej PLATINUM przy DD >= 6%).
- **Time Decay:** Statystyczna analiza degradacji pozycji w czasie zamyka przetrzymywane pozycje bez dynamiki, chroniąc przed kosztami funding rate.

### C. Pakiet BitBase (25.11.2026)
- **Skaner i plan:** SL skanera wynosi `1.4x ATR`, akceptowany zakres to `1.2x–1.6x ATR`, a odległość jest ograniczona do `2.2%`; zarówno skaner, jak i samodzielny kalkulator odrzucają poziomy poza tymi granicami (planner pomija kontrolę ATR, gdy ATR nie został podany). Oddzielny plan liczy ryzyko `1.5%` skonfigurowanego kapitału, `max_safe_lev = max(1, int(50 / sl_pct))`, margin oraz cele TP `0.75R / 1.5R / 2.5R` z udziałami `50% / 30% / 20%`.
- **Prezentacja i Telegram:** ANSI i statusy Telegrama używają mapowania A/GOTOWY na zielono, B/TRIGG. na żółto, C/odrzucone na czerwono. Automatyczny alert Live wymaga nowego sygnału Grupy A (`>=75%`) w limicie ceny; zawiera Entry/SL/TP1–3/LEV/MARG/ryzyko i wynik Pattern Matchera. Ręczne skanowanie z menu nadal pokazuje wyniki na żądanie.
- **Pozycje i edycje:** Powiadomienia zarządzania dotyczą tylko pozycji `OBSTAWIONE`. TP1 przesuwa monitorowany SL na Break-Even. Ostrzeżenie `PROFIT_DECAY_WARN` wymaga pozycji obstawionej i cofnięcia co najmniej `0.65R` od MFE `>=1.1R`. Komenda `/edytuj SYMBOL entry=... sl=... tp1=... tp2=... tp3=...` waliduje R:R i odległość od ATR; zapis edycji oraz wyników oryginału i edycji trafia wyłącznie do `user_overrides.json`.
- **Pattern Matcher:** Win-rate porównuje wyłącznie zamknięte próbki `BITBASE_3TP_V1` z `cfd_live_history.json` i `market_shadow_lab.json`, dopasowane po ATR%, odległości od EMA200 1H, godzinie sesji, kierunku BTC i stronie transakcji. Wynik pokazuje się dopiero od 5 podobnych próbek; porównanie wyniku bota i edycji jest przewidziane dwa razy dziennie.
- **Walidacja:** Nowe reguły mają testy deterministyczne, ale nie stanowią dowodu przewagi ani wyników walk-forward. Nie uruchamiają zleceń i nie zmieniają ogólnego ryzyka `risk_guard_mod.py`.

### D. Tarcza Kapitału — Etap 1 (26.11.2026)
- **Daily Drawdown Lock:** `portfolio_mod.py` zapisuje wyłącznie lokalny, ignorowany przez Git stan `daily_guard.json`. Dla pozycji `OBSTAWIONE` śledzi dzienny wynik netto po opłacie `0.07R`; blokuje nowe pozycje i automatyczne alerty wejścia po dwóch kolejnych SL lub stracie dziennej >=3.5% kapitału bazowego. Dzień rozliczany jest według `Europe/Warsaw`, a blokada wygasa o północy następnego dnia. Telegram `/status` pokazuje stan i wynik, `/unlock` wymaga potwierdzenia przyciskiem; skaner nadal pracuje i zapisuje wyniki dla AutoTunera.
- **Limit kierunkowy:** Maksymalnie dwie obstawione pozycje w tym samym kierunku; limit spada do jednej, gdy bezwzględna zmiana BTC w ostatniej godzinie przekracza 1.5%. Brak wiarygodnej zmiany BTC używa konserwatywnego limitu jednej pozycji. Kolejne sygnały otrzymują `CORRELATION_GUARD`, pozostają widoczne w konsoli i nie generują alertu wejścia.
- **Płynność i funding:** Bitget USDT-Futures filtruje obrót dobowy poniżej 15M USDT. Karta sygnału może zawierać `WYSOKI FUNDING`, gdy niekorzystna stawka przekracza 0.05% i do najbliższego rozliczenia UTC 00:00/08:00/16:00 pozostaje mniej niż 30 minut.
- **Zakres walidacji:** Testy deterministyczne obejmują progi płynności i funding, limity korelacji, dzienny rollover, dwa SL z rzędu, próg straty oraz ręczne odblokowanie. Po wdrożeniu `smart_verify.py` zakończył się kodem 0 z banerem QA PASS, a `self_test.py` kodem 0; oba uruchomienia wykonały zestaw 9/9 etapów. Etap nie stanowi dowodu przewagi strategii.

---

## 🔒 5. TWARDE STANDARDY INŻYNIERYJNE I BEZPIECZEŃSTWA
1. **Pakt Obostrzeń Giełdowych:** Zawsze uwzględniaj specyfikę BitBase Futures (min. odległość Entry-SL >= 0.35%, max SL <= 6.5%, prowizja -0.07R). Nigdy nie przywracaj giełd spotowych ani zablokowanych API (Binance/Bybit jako bezpośrednie źródło egzekucji).
2. **Zasada Podwójnej Naprawy:** W razie wykrycia defektu należy: a) natychmiast naprawić kod źródłowy, b) dopisać permanentną regułę prewencyjną do `auto_repair_mod.py`.
3. **Nadzór AST Scope-Guard & QA 5.0:** Każda funkcja musi posiadać pełny docstring, prawidłową liczbę argumentów, zadeklarowane zmienne (brak NameError) i przejść bezbłędnie audyt `smart_verify.py`.
4. **DevSecOps (Zero Secret Leaks):** Bezwzględny zakaz commitowania tokenów Telegrama (`bot_token`), kluczy API, tokenów GitHuba czy prywatnych plików stanu (`tg_config.json`, `active_positions.json`).

---

## 📋 6. OTWARTE ZADANIA I ROADMAPA
- [x] Utworzenie ustrukturyzowanego archiwum `archive/legacy_code/` i `archive/legacy_docs/`.
- [x] Opracowanie i wdrożenie `PROJECT_MASTER.md` jako Single Source of Truth.
- [x] Odchudzenie `AGENTS.md` do zwięzłej specyfikacji inżynieryjnej (poniżej 45 linii).
- [x] Implementacja nadrzędnego dyrygenta `orchestrator.py` z cyklem `run_master_cycle()`.
- [x] Implementacja 6 ulepszeń ze Sprintu 24H (`risk_guard_mod.py`, `time_decay_mod.py`, filtry stablecoinów, fallback AI, sesja londyńska, zabezpieczenie parsera JSON).
- [x] Rozszerzenie Web UI o formularz konfiguracji ryzyka (`/api/save_risk`) i status Safe-Lock.
- [x] Aktualizacja `smart_verify.py` o nowe moduły do pełnego wyniku PASS.
- [ ] Dalsze zbieranie próbek `LIVE_FORWARD` w trybie ciągłym i cotygodniowy re-trening wag Meta-Brain.
n## ROADMAPA OD 01.12.2026: SAMOUCZACA SIE PETLA PREDYKCJI (SELF-CALIBRATING ENGINE)n- CEL: Zamknieta petla Prognoza (forecast_ledger.json) -> Audyt Rzeczywistosci (Drift = Real_WR - Predicted_WR netto -0.07R) -> Bezpieczna Korekta Wag (EMA alpha=0.15, clamp +/-5%, min N>=20) w module self_learning_loop_mod.py (0 tokenow AI 24/7).n- ROZSZERZENIE Tydzien 2 (regime_predictor_mod.py): Funding Rate Bitget, szerokosc rynku TOP-100 Altcoin Breadth, kompresja ATR.n- KRYTERIUM AKCEPTACJI: walk_forward_mod.py (OOS > baza, Monte Carlo >= 85%) + python smart_verify.py.n

## 8. PROTOKOL TURBO-SPEED I ZERO-ERROR (OSZCZEDZANIE LIMITOW AI)
1. ZAKAZ WIELOLINIOWYCH SKRYPTOW W POWERSHELL/TELEGRAM: Generuj wylacznie jednoliniowe komendy lub krotkie prompty bez zagniezdzonych cudzyslowow.
2. PODZIAL ROL: Telefon (Termux) zapisuje wylacznie dane (*.json), Laptop/IDE modyfikuje wylacznie kod (*.py, *.md). Zawsze uzywaj git pull --rebase --autostash.
3. ATOMOWE ZADANIA: 1 sesja AI = 1 konkretny modul na lekkim modelu (Gemini Flash standard). Tryby High/Sonnet max 1x/tydzien.
4. AKTUALIZACJA TESTOW: Kazda zmiana logiki w rdzeniu musi od razu aktualizowac odpowiadajacy test w self_test.py przed uruchomieniem smart_verify.py.

### 5. ROZSZERZENIE KORELACJI: LEAD-LAG, DECOUPLING I CLUSTER RISK CAP (po 01.12.2026)
- 1) Lead-Lag Alpha: Wykrywanie opoznionych tokenow w klastrze (r > 0.80), gdy lider (BTC/SOL) juz ruszyl.
- 2) Decoupling Detector: Wyroznianie tokenow odpornych na spadki BTC (r < 0.30 + wysoki wolumen) jako niezaleznych okazji ALFA.
- 3) Cluster Risk Cap: Zamiast calkowitej blokady CORR!, dzielenie limitu ryzyka klastra ($3.00) po polowie ($1.50 + $1.50) miedzy 2 najsilniejsze setupy z tego samego klastra.
- KRYTERIUM AKCEPTACJI: Walidacja w walk_forward_mod.py (OOS > baza, Monte Carlo >= 85%) + python smart_verify.py.

### 6. ARSENAL QUANT 2026 — MIKROSTRUKTURA I ZARZADZANIE KAPITALEM (po 01.12.2026)
- 1) Liquidation Magnet (liquidation_map_mod.py): Szacowanie skupisk likwidacji z Open Interest i Funding Rate Bitget (unikanie wejsc przed Stop-Huntem i lapanie odbic po kaskadzie).
- 2) VPIN Toxicity Detector (vpin_flow_mod.py): Mierzenie nierownowagi wolumenowej w paczkach wolumenu (wykrywanie przeplywu poinformowanego kapitalu przed ruchem ceny).
- 3) Real-Time Orderbook Slippage Guard: Sprawdzanie glebokosci 5 poziomow Bid/Ask przed statusem GOTOWY (blokada sygnalow przy pustym arkuszu/duzym spreadzie).
- 4) Fractional Kelly Sizer: Dynamiczne skalowanie ryzyka (0.75% - 2.0% kapitalu) na podstawie skalibrowanej skutecznosci z self_learning_loop_mod.py.
- KRYTERIUM AKCEPTACJI: Kazdy modul wdrazany osobno (1 sesja = 1 modul) i zatwierdzany wylacznie po przejsciu walk_forward_mod.py (OOS > baza, Monte Carlo >= 85%) oraz python smart_verify.py.
- 4) Asymmetric Tail Correlation: Osobne liczenie korelacji i Bety dla swiec spadkowych BTC (Downside Beta - tarcza dla LONG) oraz wzrostowych BTC (Upside Beta - wybor lidera o najwyzszej dynamice).


## 💓 OSTATNI CYKL ORCHESTRATORA (LIVE):
- **Timestamp:** `2026-12-09 09:44:29`
- **QA Status:** `QA 5.0 PRO+ | Docs:310 | 668850MB | 9/9 ETAPOW OK | Pule: 69/80/100 | Tuner: 58% | Baza: 90 HIST + 0 LIVE`
- **Kapitał & Safe-Lock:** `200.0$` | Safe-Lock: `STANDBY`
- **Obsuwa (DD):** `-0.0%` (Limit: `6.0%`)
- **Time-Decay Exit:** `APPROVED_FOR_PROD` (Cutoff: `360m`)
- **Auto-Repairs:** `3 wykonanych napraw`


---

## 🎯 7. ZAMROŻONY PLAN PRAC (ARCHITEKT AUDIT — 2026-12-14)
1. **ZAMROŻENIE KODU NA 72H (2026-12-14 -> 2026-12-17):** Zero zmian w plikach `.py` obu projektów, aby zebrać czystą próbę `LIVE_FORWARD` (odblokowany `VPIN`, `STOP_ATR = 1.85`, brak gonienia `> 0.45 ATR`) oraz pełne 72h wektorów `T0` w `GENESIS`.
2. **ODCHUDZENIE CRYPTOPRO (PO 72H NA PODSTAWIE DANYCH):**
   - Wyzerowanie wag modułów, które w `shadow_rejects.jsonl` mają więcej `MISSED_WIN` niż `SAVED_LOSS`.
   - Dodanie delty `Open Interest` (`ΔOI 1h`) w `alpha_pro_mod.py` (odróżnienie prawdziwego napływu kapitału od short-covering).
   - Stopniowe wydzielenie bota Telegrama i serwera WWW z monolitu `crypto_pro.py` (~3600 linii).
3. **KOREKTA STATYSTYCZNA GENESIS (PO 72H):**
   - Podniesienie progu wyświetlania istotnych korelacji z `3` do `14` zweryfikowanych dni (`p-value < 0.05`), aby wyeliminować pozorne korelacje (*spurious correlations*).
4. **TARCZA AEGIS-SHIELD (ETAPOWO):**
   - Najpierw lekki 1-plikowy strażnik plików-pułapek (`inotify`) + skaner obcych procesów (`sshd/adbd`) w Termuxie; pełny symulator *Honeypot* i aplikacja `.apk` dopiero po ustabilizowaniu zysków CFD.

### 8. PODPISY PACZEK DANYCH & ODDZIELNA APLIKACJA AEGIS-SHIELD (ZAPISANE 2026-12-14)
- **Osobne zabezpieczenie paczek danych:** Każda paczka eksportowa z `CryptoPro` i `GENESIS` będzie podpisana `SHA3-512`, zaszyfrowana `AES-256-GCM` pod eksport oraz zakotwiczona w łańcuchu Bitcoin `.ots`.
- **3 oddzielne aplikacje:** `GENESIS Vault`, `CryptoPro CFD` oraz natywna aplikacja Android `AEGIS-SHIELD APK` (Kotlin: `VpnService` firewall + Biała Lista banków + `inotify` Canary Traps + `Ekran/Akcelerometr/Biometria TEE`).

### 9. DOPISANE ZADANIA PO ZAKOŃCZENIU TESTU 72H (2026-12-14 19:06)
- **Wyrównanie `cfd_live_bg_loop`:** Usunięcie blokera w automatycznej pętli `15m`, przez który `Puls CFD Live` zerował surowe trafienia (`A:9 B:24 C:8 -> 0`), podczas gdy ręczny skan `bg_cfd10` działał poprawnie.
- **Rozbudowa `tradfi_scanner_mod.py`:** Dodanie paska postępu na żywo w Telegramie, podziału wyników na Grupy jakościowe (`A >= 75%`, `B 60-74%`, `C 45-59%`) oraz wyróżnionej sekcji `🟩 PEWNE OKAZJE TRADFI` na górze raportu.
- **Korekty `GENESIS` (`ecosystem_sync.py` + `dashboard.py`):** Zamiana klucza `tmux_session` na `session` dla `master_supervisor.py` oraz poprawka cudzysłowów w linkach definicji.
- **Hierarchiczna Karta Kryteriów na Telegramie (`format_tg_card`):** Wyświetlanie przy każdym sygnale licznika `X/8` z podziałem na 3 poziomy ważności: 🔴 Krytyczne (Trend 1D/4H, Slippage arkusza, Red-Team/Nash), 🟡 Wysokie (Wolumen >1.5x, ADX >=20, VPIN) oraz 🟢 Dodatkowe (Sesja NY/Azja, Funding, Zgoda GENESIS).
- **Czytelny format Baterii Kryteriów (`format_tg_card` + przycisk `📋 Kryteria`):** Zamiast ściany tekstu na karcie główniej: 1 linia wizualna `📊 Jakość: 7/8 [🟩🟩🟩 🟨🟨⬛ 🟦🟦]` + max 1 krótki powód braku (np. `⚠️ Brakuje: Wolumen 1.2x`) oraz osobny przycisk `📋 Kryteria` rozwijający pełną listę na żądanie.

### 10. POMYSŁY ROZWOJOWE NA KOLEJNE ETAPY (LUŹNA DYWAGACJA — 2026-12-14)
1. **Alibi Pozycji (`Bot vs Ty`):** Po zamknięciu zagrania `OBSTAWIONE` lub `/edytuj` automatyczne 1-liniowe porównanie wyniku użytkownika z oryginalnym planem bota.
2. **Radar Cichej Akumulacji (*Pre-Breakout Whispers*):** Wykrywanie wąskiej konsolidacji przy rosnącym `Open Interest` i ujemnym `Funding Rate` przed właściwym wybiciem.
3. **Wspólny Indeks Pogody Rynkowej:** Jedna linijka na górze raportu łącząca `GENESIS MRI` z reżimem BTC i wskazująca najlepszy styl gry na dany dzień.
4. **Tygodniowy Audyt Chirurgiczny Wag:** Automatyczne zerowanie (`0.0x`) filtrów, które w 30-dniowym oknie mają więcej `MISSED_WIN` niż `SAVED_LOSS`.
- **Audyt Skanera Lotów (Wrocław – Praga / Rozbieżności Godzin):** Weryfikacja źródeł danych API, przeliczania stref czasowych (`UTC` vs `Europe/Warsaw`), różnic między czasem rozkładowym (*Scheduled*) a rzeczywistym (*Actual/Estimated*) oraz eliminacja błędnych połączeń przesiadkowych.
  - *Szczegóły FlixBus/Loty (Wrocław–Praga):* Audyt cięcia stringów czasu (`UTC` vs `Europe/Warsaw`), mapowania wielu przystanków (Wrocław/Praga) i przesiadek, zapis `last_flix_raw.json` przy zwykłym wyszukiwaniu (0 extra tokenów) oraz adaptacyjny TTL cache (6-12h dla bliskich dat, 7d dla dalekich).

### 11. POPRAWKA KARTY RYZYKA I MARGINU W TELEGRAMIE (ZAPISANE 2026-12-16 16:35)
- **Dokładny Margin i Liczba Sztuk pod Ryzyko ($3.00):** Naprawa pola `MARG:` w `format_tg_card` w `crypto_pro.py`, aby przy `Ryzyko: $3.00` wyświetlało rzeczywisty wymagany margin (`Ryzyko / (|Entry - SL| / Entry) / LEV`, np. `$10.06` zamiast mylącego `$96.35`) oraz dokładną liczbę sztuk/kontraktów do wpisania na BitBase (np. `2 308 DOGE`).
- **Automatyczny poziom Break-Even (SL na zero):** Wyświetlanie w karcie progu zabezpieczenia pozycji na zero wraz z uwzględnieniem prowizji giełdowej (`~0.10%`).
- **Alarm Telegram Break-Even (`+0.5R`):** Automatyczne powiadomienie na Telegram dla pozycji z klikniętym `✅ Obstawiłem [PARA]` w chwili osiągnięcia `+0.5R` zysku, zawierające dokładną cenę przesunięcia Stop-Lossa na zero z uwzględnieniem prowizji giełdowej (`~0.10%`).
- **Wyliczenie Break-Even z góry + Próg aktywacji (`+0.5R`):** Wyświetlanie na karcie alertu dokładnej ceny `BE` (uwzględniającej `~0.12%` prowizji giełdowej) oraz poziomu aktywacji (`+0.5R`), po którego osiągnięciu `Strażnik Portfela 60s` wysyła natychmiastowy alarm na Telegram z gotową ceną do wpisania w Stop-Loss.

---

## 🛠️ 12. KOMPLETNA LISTA WDROŻEŃ NA JUTRO (CZWARTEK 17.12 PO 16:36 — PO ZAKOŃCZENIU TESTU 72H)
1. **Usunięcie sztucznego progu `101%` w `cfd_live_bg_loop` (`crypto_pro.py`):** Wyrównanie pętli automatycznej `15m` z ręcznym skanem `bg_cfd10` (zastąpienie blokady `min_p_l = 101` w godz. 08:00–13:00 realnym progiem + warunkiem `EMA200 1H`), aby `Puls CFD Live` wyłapywał okazje na równi ze skanem ręcznym.
2. **Rozbicie monolitu `crypto_pro.py` na mniejsze, niezależne moduły (Izolacja funkcji):**
   - Wydzielenie obsługi kart, menu i listenera Telegrama do osobnego modułu (`tg_bot_ui_mod.py`),
   - Wydzielenie audytora historycznego `1m/5m` i tabel statystyk do osobnego modułu (`history_auditor_mod.py`),
   - Wydzielenie pętli tła i eksportu pakietów do osobnego modułu (`bg_workers_mod.py`), aby zmiana jednego parametru nigdy nie naruszała innych funkcji.
3. **Karta Ryzyka, Marginu i Break-Even (`format_tg_card` + `fast_active_positions_loop`):**
   - Poprawka wyświetlania `MARG:` i dokładnej liczby sztuk tokenów pod stałe ryzyko (`$3.00`, np. `MARG: $10.06` zamiast `$96.35`),
   - Wyliczanie z góry ceny `Break-Even` z uwzględnieniem prowizji (`~0.12%`) na karcie alertu oraz natychmiastowy alarm na Telegramie po osiągnięciu `+0.5R` zysku.
4. **Czytelna Bateria Kryteriów + Rozbudowa `tradfi_scanner_mod.py`:**
   - Dodanie na karcie 1-liniowego wskaźnika `📊 Jakość: X/8 [🟩🟩🟩 🟨🟨⬛ 🟦🟦]` + przycisku `📋 Kryteria` rozwijającego szczegóły na żądanie,
   - Dodanie paska postępu, podziału na Grupy A / B / C i sekcji `🟩 PEWNE OKAZJE TRADFI` w `tradfi_scanner_mod.py`.
5. **Odchudzenie wag na podstawie danych 72H (`LIVE_FORWARD`):** Wyzerowanie filtrów z ujemnym bilansem w `shadow_rejects.jsonl`, odświeżanie mostu `GENESIS` co 1h oraz korekta klucza `session` w `ecosystem_sync.py`.
- **Naprawa i czytelny format Strażnika Portfela (`portfolio_mod.py`):** Zapis `initial_stop` przy otwarciu (likwidacja błędu `+980000.0R` przy przesuwaniu SL na BE), rozdzielenie zielonego komunikatu `💰 ZAMKNIĘTO NA TRAILING/BE` od czerwonego `🚨 STOP LOSS` oraz przejrzysty 3-liniowy szablon `👉 CO TERAZ ZROBIĆ` bez ściany tekstu.
- **Zrozumiały język dla początkujących i symulacji (`portfolio_mod.py` + `fast_active_positions_loop`):** Każdy alert TP/SL/BE podaje dokładną liczbę sztuk do zamknięcia oraz ile zostaje w grze (np. `TP1: zamknij 50% (1000 szt.), zostaje 1000 szt., przesuń SL na 0.0435 — pozycja w 100% bezpieczna`), zero skrótów MFE/MAE i zero sprzecznych komunikatów na jednym ekranie.
- **Moduł Auto-Egzekucji Bitget Demo (`bitget_demo_executor_mod.py`):** Niezależny silnik testowy łączący się przez klucze Bitget Demo API (`paptrading=1`, zero realnych środków) do automatycznego otwierania sygnałów Grupy A, ustawiania SL/TP oraz przesuwania SL na Break-Even w warunkach rzeczywistej książki zleceń — jako poligon doświadczalny przed ręczną grą na BitBase.
  - *Rozszerzenia Bitget Demo (`bitget_demo_executor_mod.py`):* 1) Odznaka `🏅 POTWIERDZONE NA DEMO` na kartach BitBase; 2) Test A/B wyjść (`Partial TP + BE` vs `Trailing Stop`); 3) Cicha egzekucja w tle z 1 zbiorczym raportem o `20:00`; 4) Obowiązkowe zlecenia `Server-Side SL/TP` wysyłane na serwery giełdy w jednym pakiecie z otwarciem pozycji.

### 13. PEŁNY SILNIK ANALIZY I SAMOUCZENIA (POST-TRADE + MAKRO + COIN DNA — ZAPISANE 2026-12-16)
1. **Post-Trade Tracker (+4h po zamknięciu):** Automatyczna klasyfikacja każdego zagrania na 4 lekcje: `IDEALNE WYJŚCIE`, `ZA WCZESNE WYJŚCIE` (ucieczka trendu po TP1/BE), `ZA WĄSKI SL (SZPILKA)` oraz `DOBRA OBRONA`.
2. **Fuzja Makro-Skuteczności (`GENESIS ↔ Bitget Demo`):** Korelowanie wyników strategii z indeksami `GENESIS` (`Geo`, `Prawo`, `Społ.`, `Kp`, `MRI`), aby automatycznie dopasowywać kierunek i wagę ryzyka do pogody globalnej.
3. **Coin DNA & Auto-Cooldown (7 dni):** Indywidualny bilans dla każdej pary — po 3 stratach z rzędu na Bitget Demo para dostaje automatyczną 7-dniową blokadę alertów dla konta realnego BitBase.
4. **Cotygodniowy Raport Nauczyciela (Niedziela 18:00):** Zwięzłe podsumowanie najlepszych godzin, dni, par oraz rekomendacja kalibracji po prowizjach.

### 14. TWARDA ZASADA ARCHITEKTONICZNA: ZERO NOWYCH BRAMEK BLOKUJĄCYCH (ZAPISANE 2026-12-16)
- **Tryb Cichego Obserwatora (Read-Only Research):** Wszelkie nowe moduły analityczne (Post-Trade Tracker, Coin DNA, Korelacje Makro GENESIS) działają wyłącznie jako pasywne rejestry badawcze w tle i **nie mogą blokować żadnych sygnałów**.
- **Warunek włączenia jakiejkolwiek nowej blokady w przyszłości:** Wymagane minimum **100+ rozliczonych próbek `LIVE_FORWARD`** oraz pozytywny egzamin **Walk-Forward OOS + Monte Carlo >= 85%** potwierdzający wyższy zysk netto po prowizji `-0.07R` względem obecnej wersji.
- **Wieczysty zapis w `GENESIS WORM` z zabezpieczeniami:** Wszystkie wyniki `Bitget Demo`, `Post-Trade (+4h)`, `Coin DNA` oraz migawki skanów są automatycznie przekazywane do łańcucha WORM w `GENESIS` (`SHA3-512` + `BLAKE2b` + dzienne kotwiczenie w sieci Bitcoin `.ots` + tag wiarygodności obecności), w trybie czystego archiwum bez blokowania sygnałów.

### 15. DŁUGOFALOWE WYKORZYSTANIE DANYCH & DATA ROOM (ZAPISANE 2026-12-16)
- **Komercyjny Data Room (`GENESIS`):** Generowanie kompletnej paczki B2B (`dataset_clean.csv` + `data_dictionary.md` PL/EN + `authenticity_certificate.json` + dowody Bitcoin `.ots`) gotowej do licencjonowania funduszom i instytutom AI jako nieskażone dane historyczne (*anti-Model Collapse*).
- **Pasywne tagowanie kontekstu (Zero bramek):** Dopisywanie do rejestru WORM odczytów *Fear & Greed*, tagów wydarzeń makro (`FED / CPI / EBC`) oraz mapy sezonowości dni tygodnia i godzin (`Day/Hour Heatmap`).

### 17. DRUGA FALA POMYSŁÓW BADAWCZYCH I PRZYSZŁOŚCIOWYCH (ZAPISANE 2026-12-16)
- **Sejsmograf Internetu & Blokad:** Monitoring nagłych awarii/blokad węzłów sieciowych i DNS w regionach świata przed oficjalnymi komunikatami.
- **Detektor Skrajnego Języka & Rejestr Paradoksów Rynkowych:** Zapisywanie dni łamania klasycznych korelacji (np. Złoto + Dolar + Nasdaq wbrew podręcznikom) jako unikalnego katalogu „czarnych łabędzi”.
- **Wirtualna Rada 3 Doradców AI (Ryzyko vs Trend vs Statystyk):** Cotygodniowy przegląd wyników z twardym wetem dla nieudowodnionych hipotez.
- **Samowystarczalny Plik Muzeum HTML (Offline 2046):** Eksport pojedynczego pliku HTML działającego bez internetu i bez serwera za 20 lat, z wbudowaną wyszukiwarką wzorców i certyfikatem `SHA3-512` + `Bitcoin`.

### 18. TRZECIA FALA POMYSŁÓW WIZJONERSKICH (2026–2046 — ZAPISANE 2026-12-16)
- **Widmo Eteru i Gęstość Sygnałów (Krzyki, Wrocław):** Pasywny zapis liczby sieci Wi-Fi/5G/BLE i natężenia pola magnetycznego µT jako 20-letni ślad ewolucji infrastruktury bezprzewodowej.
- **Osobisty Wynik Briera (*Brier Score*):** Moduł `/prognoza` oceniający trafność własnych przewidywań użytkownika w zestawieniu z algorytmami AI.
- **Detektor Znikających Narracji & Kapsuły Czasu (5/10/20 lat):** Śledzenie tematów, które nagle znikają z mediów bez wyjaśnienia, oraz notatki z zamkiem czasowym zakotwiczone w Bitcoinie.
- **Lokalny Indeks Siły Nabywczej (Wrocław / PLN) & Offline Mesh Sync:** Miesięczny zapis realnych cen koszyka dóbr obok Złota/BTC oraz bezinternetowy transfer paczek WORM między urządzeniami.
- **Archeologia Cyfrowa & Suwerenność (50–100 lat):** Zapis rzeczywistych kosztów życia we Wrocławiu (najem, prąd, paliwo, usługi), ewolucji języka sieci, kamieni milowych nauki (od hipotezy do wdrożenia) oraz historii przepisów o prywatności, gotówce i szyfrowaniu w czystym, otwartym formacie UTF-8.

### 20. KANON TYSIĄCLECIA — ARCHITEKT PROJEKTU (HORYZONT 20 / 100 / 1000 LAT — ZAPISANE 2026-12-16)
- **Kamień z Rosetty XXI Wieku (*Self-Decoding Primer*):** Każdy eksport zaczyna się od czystego, nieskompresowanego tekstu UTF-8 definiującego matematykę, stałe fizyczne (cez-133, pierwiastki), strukturę danych oraz pełny kod źródłowy parsera — czytelny za 1000 lat bez zewnętrznego oprogramowania.
- **Ślad Przejścia Gatunkowego (*Threshold of Synthetic Minds*):** Surowy, nieedytowany zapis dialogu człowieka z pierwszymi systemami AI z lat 2026+ (błędy, wahania, sposób rozumowania obu stron w jedynym takim momencie w historii gatunku).
- **Mapa Niezrozumianego (*Edge of Ignorance*):** Rejestr zjawisk, paradoksów i granic nauki uznawanych w 2026 roku za niewyjaśnione lub niemożliwe.
- **Atlas Cichej Codzienności & Zegar Astronomiczny (`51.08°N, 17.02°E`):** Zapis codziennych kosztów pracy i życia, zmysłowych obserwacji z konkretnego punktu Ziemi oraz pozycji planet i aktywności Słońca jako niezmiennego datownika na 1000 lat.

### 21. COMIESIĘCZNA KAPSUŁA MULTIMEDIALNA 2026–2046 (AUDIO + FOTO + WIDEO + AI TEMAT — ZAPISANE 2026-12-16)
- **Pojemność i Realność (240 miesięcy = ~15–23 GB):** 60s dźwięku `.wav/.flac` + zdjęcie `.jpg` + 15s wideo `.mp4` + opis + kontekst fizyczny/rynkowy GENESIS; hashe `SHA3-512` i `.ots` na GitHubie, multimedia na karcie SD + kopia domowa.
- **Automatyzacja przez Telegram (1. dzień miesiąca):** Bot wysyła unikalny temat/pytanie miesiąca, odbiera nagranie, zdjęcie i film prosto z czatu, dopisuje dane z Wrocławia i kosmosu oraz zamyka w łańcuchu WORM GENESIS.
- **Stały Kadr 20-Letni (*Time-Lapse*):** Jedno zdjęcie miesięcznie z tego samego miejsca na Krzykach we Wrocławiu przez 240 miesięcy + kwartalny zapis zwykłego paragonu i przedmiotów codziennych.

### 22. MODERNIZACJA POD PRZYSZŁOŚĆ: ŻYWY ATLAS I ARKA OFFLINE (ZAPISANE 2026-12-16)
- **Time-Echo Engine (Echo Przeszłości):** Przy każdej nowej kapsule miesięcznej automatyczne zestawienie audio/foto/wideo i notowań z tego samego miesiąca rok, 5 i 10 lat wcześniej.
- **Witness Persona Twin (Rozmowa z Archiwum Świadka):** Indeksowanie wyłącznie własnych nagrań i notatek z lat 2026–2046 z cytowaniem dokładnego bloku `SHA3-512` (zero zmyśleń).
- **Arka Offline (`ARKA_GENESIS_ROK.html`):** Roczny eksport do jednego samowystarczalnego pliku HTML działającego bez internetu i bez serwera za 100+ lat.
- **Moduł Głosu Świadka (*Voice Clone Archive*):** Zbieranie czystych próbek mowy po polsku (`.wav`/`.flac` 48 kHz, różne emocje i tempo) w zaszyfrowanym kontenerze `AES-256-GCM` (wyłącznie offline/SD, nigdy w publicznym GitHubie) pod lokalne modele syntezy głosu (XTTS/GPT-SoVITS) oraz dla przyszłego *Witness Persona Twin*.
- **Cyfrowy Bliźniak Świadka (*4-Layer Personal Digital Twin*):** Integracja 1) Głosu i Wideo (`.wav/.mp4`), 2) Pamięci Epizodycznej z Wrocławia (RAG z cytowaniem bloków `SHA3-512`), 3) Profilu Decyzji i Intuicji (`/edytuj` + *Brier Score*) oraz 4) Twardej Blokady Zmyśleń — przechowywany wyłącznie w lokalnym zaszyfrowanym sejfie `AES-256-GCM`.
- **Domowy Odcisk Holograficzny (`HOLOGRAM_SEED_2026`):** 1) Obiegowy skan wideo 4K 60fps 360° (pod rekonstrukcję 3D Gaussian Splatting), 2) Zbliżenie 4K mikromimiki i polskich samogłosek, 3) 15-minutowy bezstratny zapis głosu `.wav` 48kHz, 4) Wywiad 50 pytań o wartości i sposób myślenia — przechowywane wyłącznie w zaszyfrowanym archiwum offline `AES-256-GCM` z hashem `SHA3-512` w `GENESIS`.
- **Modułowy Rdzeń Holoprogramu / Robota (*Star Trek EMH Architecture*):** Oddzielenie warstwy pamięci, głosu i osobowości (*Sovereign Mind Core* w `AES-256-GCM`) od nośnika fizycznego + 2-minutowy zapis naturalnej gestykulacji i mowy ciała (*Kinematic Twin*), umożliwiający uruchomienie jako hologram 3D lub w ciele robota w przyszłości.
- **Moduły Dopełniające EMH (Prime Directive, Unfinished Quests, Legacy Mentor & Reed-Solomon):** 1) Własny Kodeks Etyczny i blokada podszywania się (*Prime Directive*), 2) Lista Niedokończonych Wypraw i Pytań Poznawczych jako napęd dla przyszłego robota/hologramu, 3) Tryb Przewodnika Rodzinnego z cytowaniem archiwum Wrocławia, 4) Redundancja *Reed-Solomon* (odtworzenie 100% danych nawet po zniszczeniu 1 z 3 nośników).

### 23. ARCHITEKTURA 4 ODDZIELNYCH PROGRAMÓW I SZYNA KOMUNIKACJI (ZAPISANE 2026-12-16)
- **Pełna izolacja 4 programów (Zero współdzielonych zależności krytycznych):**
  1. `CryptoPro CFD` (`~/downloads`) — handel, skanery i Bitget Demo;
  2. `GENESIS Vault` (`~/genesis_aether_vault`) — 21 sond, łańcuch WORM `SHA3-512` + Bitcoin `.ots`;
  3. `AEGIS-SHIELD` (`~/aegis_shield` + `.apk`) — niezależna tarcza telefonu, pułapki `inotify` i certyfikat obecności;
  4. `EMH Witness` (`~/emh_witness`) — niezależny program kapsuł miesięcznych, archiwum głosu i przyszłego hologramu.
- **Komunikacja wyłącznie na żądanie przez `~/.ecosystem/`:** Wymiana tylko lekkich komunikatów JSON (np. `AEGIS -> GENESIS` pieczęć obecności, `CryptoPro -> GENESIS` zapis wyników, `EMH -> GENESIS` hash pliku multimedialnego).

### 24. ALARM ZERWANEJ ŁĄCZNOŚCI & MAKSYMALIZACJA WARTOŚCI DANYCH 20Y (ZAPISANE 2026-12-16)
- **Silent Bridge Watchdog (Alarm braku odpowiedzi):** Jeśli zapytanie wysłane do `GENESIS` w `agent_dialog_bus.jsonl` pozostaje bez odpowiedzi >30 min lub `market_signals_bridge.json` wygasł >2h temu, `CryptoPro` wysyła natychmiastowy alert na Telegram.
- **5 Filarów Wartości Bazy 2046:** 1) Licznik ciągłości osi czasu (`Zero-Gap Continuity %`) z oznaczaniem `REALTIME` vs `BACKFILLED`; 2) Priorytet surowych szeregów liczbowych nad streszczeniami; 3) Podwójne kotwiczenie czasu (`Bitcoin .ots` + `drand` + dwa repozytoria Git); 4) Zapis danych sprzed oficjalnych korekt; 5) Nieprzerwany ciąg 240 comiesięcznych kapsuł z Wrocławia.
- **Zasada 100% Bezstratności (Quality Over Storage):** Zakaz kompresji stratnej na każdym etapie: dane tekstowe/liczbowe w czystym UTF-8 bez przycinania pól (ew. wyłącznie bezstratny ZIP/GZIP zachowujący 1:1 hash `SHA3-512`), audio w bezstratnym `.wav` (48 kHz/24-bit) lub `.flac`, zdjęcia w RAW `.dng` + pełny `.jpg`, a wideo wysyłane jako surowy plik bez kompresji komunikatora (karta SD 256 GB + kopia offline).
- **Wieczysta archiwizacja przed obcinaniem plików JSON (`CryptoPro`):** Przed przycięciem buforów roboczych (`forecast_ledger.json` 500, `cfd_live_history.json` 100, `shadow_rejects.jsonl` 300) automatyczny zrzut wypychanych rekordów do comiesięcznych plików `archive_data/YYYY_MM.jsonl` + zapis sumy `SHA3-512` w `GENESIS WORM` (zero utraty danych przez 20+ lat przy zachowaniu pełnej szybkości telefonu).
- **Matematyczne Auto-BE z góry na BitBase (ochrona przed nagłą szpilką):** Wyświetlanie na karcie ceny `Auto-BE TP (50% sztuk na 1.0R + prowizja)`, dzięki której realizacja 50% pozycji na serwerze giełdy automatycznie zeruje ryzyko drugiej połowy na pierwotnym SL bez konieczności ręcznego przesuwania SL podczas gwałtownego odbicia.
