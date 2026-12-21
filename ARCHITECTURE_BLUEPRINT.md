# 🏛️ ARCHITECTURE BLUEPRINT — STANDARD BUDOWY PROJEKTÓW EKOSYSTEMU
*Dotyczy wszystkich projektów: MERCURIUS (:5000), GENESIS (:5090), VIATOR (:8765), NEXUS (:5555).*

## 1. Złota Zasada 5 Warstw (Zero Monolitu)
Każdy projekt w katalogu `~/` musi zachować ścisły rozdział warstw:
1. **`core/` lub główny plik (`crypto_pro.py`, `dashboard.py`)** — zamrożony rdzeń (API, baza danych, serwer WWW). Nigdy nie modyfikować go przez tekstowe `replace()` przy dodawaniu nowych funkcji.
2. **`plugins/*.py` + `hook_bus_mod.py`** — wszystkie nowe funkcje, strategie i eksperymenty tworzone wyłącznie jako izolowane wtyczki podpięte pod zdarzenia (`on_scan_hit`, `on_paper_close`, `on_tg_button`, `on_tg_command`).
3. **`templates/*.html`** — wszystkie widoki WWW oddzielone od kodu Pythona (zero wielolinijkowych f-stringów z HTML w plikach `.py`).
4. **`tests/test_core_invariants.py` + `safe_deploy.py` + `rollback_last.py`** — każde wdrożenie przechodzi najpierw szybkie testy offline (`0.2s`), analizę AST (`smart_verify.py`), automatyczny wpis do `CHANGELOG.md` i synchronizację z GitHubem (`orchestrator.py`).
5. **`auto_ai_engineer.py` (sesja `tmux: ai_engineer`)** — zewnętrzny nadzorca AI działający w tle, który wykrywa usterki, pobiera aktualizacje z GitHuba (`git pull`) i naprawia kod bez udziału człowieka.

## 2. Protokół Komunikacji Między Projektami (`~/.ecosystem/`)
- `market_signals_bridge.json` — dyrektywy makro (`GENESIS` -> `MERCURIUS`).
- `cfd_feedback_loop.json` — zanonimizowane wyniki transakcji (`MERCURIUS` -> `GENESIS`).
- `nexus_alerts_feed.json` — strumień ostatnich zdarzeń ze wszystkich projektów dla kokpitu `NEXUS (:5555)`.
- `paper_trading_summary.json` — bieżący stan sprawności AI/Ludzkiej oraz sald `KRYPTO` i `TRADFI` dla kokpitu `NEXUS`.
