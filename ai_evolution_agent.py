

import os
import json
import time
import shutil
import subprocess
import math
import re
import walk_forward_mod as wf

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FALLBACK_MODELS = ["gemini-3.8-flash", "gemini-3.8-flash-lite", "gemini-3.5-flash-lite"]
JOURNAL_FILE = "EVOLUTION_JOURNAL.md"
RAPORT_24H_FILE = "raport_24h_dla_ai.txt"
TG_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tg_config.json")
FORECAST_LEDGER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "forecast_ledger.json")
AI_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ai_config.json")


def get_api_key():
    """Returns the Gemini key from the environment, module state, or local AI config."""
    environment_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if environment_key:
        return environment_key
    if API_KEY:
        return API_KEY
    if not os.path.exists(AI_CONFIG_FILE):
        return ""
    try:
        with open(AI_CONFIG_FILE, "r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except (OSError, json.JSONDecodeError) as err:
        print(f"EVOLUTION_AI_CONFIG_ERR: {type(err).__name__}", flush=True)
        return ""
    if not isinstance(config, dict):
        print("EVOLUTION_AI_CONFIG_ERR: expected a JSON object", flush=True)
        return ""
    gemini_config = config.get("gemini", {})
    gemini_config = gemini_config if isinstance(gemini_config, dict) else {}
    key = (
        config.get("GEMINI_API_KEY")
        or config.get("gemini_api_key")
        or config.get("api_key")
        or gemini_config.get("api_key")
        or ""
    )
    return str(key).strip()


def _redact_autofix_diagnostic(value):
    """Removes common credential formats before an issue description is sent to Gemini."""
    diagnostic = str(value or "")[:2000]
    diagnostic = re.sub(r"\b\d{6,10}:[A-Za-z0-9_-]{20,}\b", "[REDACTED_TELEGRAM_TOKEN]", diagnostic)
    diagnostic = re.sub(r"\bAIza[0-9A-Za-z_-]{20,}\b", "[REDACTED_GEMINI_KEY]", diagnostic)
    diagnostic = re.sub(
        r"(?i)\b(api[_-]?key|token|secret|password|authorization)\b\s*[:=]\s*[\"']?[^,\s\"']+",
        r"\1=[REDACTED]",
        diagnostic,
    )
    diagnostic = re.sub(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*", "Bearer [REDACTED]", diagnostic)
    return diagnostic


def _curl_config_value(value):
    """Escapes a value for curl's stdin-based config file."""
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\r", "\\r").replace("\n", "\\n") + '"'


def _curl_post_json(url, payload, headers=None):
    """Posts JSON with curl while keeping credentials and request data out of argv."""
    config_lines = [
        f"url = {_curl_config_value(url)}",
        'request = "POST"',
        "max-time = 30",
    ]
    for header_name, header_value in (headers or {}).items():
        config_lines.append(
            f"header = {_curl_config_value(f'{header_name}: {header_value}')}"
        )
    config_lines.append('header = "Content-Type: application/json"')
    config_lines.append(
        f"data = {_curl_config_value(json.dumps(payload, ensure_ascii=False))}"
    )
    result = subprocess.run(
        ["curl", "-sS", "--write-out", "\n%{http_code}", "--config", "-"],
        input="\n".join(config_lines) + "\n",
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"curl failed ({result.returncode}): {result.stderr.strip()[:300]}")
    if "\n" not in result.stdout:
        raise RuntimeError("curl returned no HTTP status code")
    response_text, status_text = result.stdout.rsplit("\n", 1)
    if not status_text.isdigit() or not 200 <= int(status_text) < 300:
        raise RuntimeError(f"HTTP {status_text or 'unknown'}: {response_text[:300]}")
    try:
        response = json.loads(response_text)
    except json.JSONDecodeError as err:
        raise RuntimeError(f"curl returned invalid JSON: {err}") from err
    if not isinstance(response, dict):
        raise RuntimeError("curl returned a non-object JSON response")
    return response


def send_tg(txt):
    """Wysyla raport z cyklu ewolucji na Telegrama."""
    if not os.path.exists(TG_CONFIG_FILE):
        return
    try:
        tc = json.load(open(TG_CONFIG_FILE, encoding="utf-8-sig"))
        tk, cid = tc.get("token", "").strip(), tc.get("chat_id", "").strip()
        if not (tk and cid):
            return
        u = f"https://api.telegram.org/bot{tk}/sendMessage"
        response = _curl_post_json(
            u,
            {"chat_id": cid, "text": txt, "parse_mode": "HTML"},
        )
        if response.get("ok") is not True:
            raise RuntimeError("Telegram API rejected the evolution alert")
    except (OSError, subprocess.TimeoutExpired, RuntimeError, ValueError) as err:
        print(f"EVOLUTION_TELEGRAM_ERR: {type(err).__name__}: {err}", flush=True)


def _load_forecast_ledger_insights():
    """Returns bounded aggregate calibration insights without symbols or trade identifiers."""
    if not os.path.exists(FORECAST_LEDGER_FILE):
        return "forecast ledger unavailable: file missing"
    try:
        with open(FORECAST_LEDGER_FILE, "r", encoding="utf-8") as ledger_file:
            ledger = json.load(ledger_file)
    except (OSError, json.JSONDecodeError) as err:
        print(f"EVOLUTION_LEDGER_ERR: {type(err).__name__}: {err}", flush=True)
        return "forecast ledger unavailable: read or JSON error"
    if not isinstance(ledger, list):
        return "forecast ledger unavailable: invalid format"

    audited = []
    open_count = 0
    for row in ledger:
        if not isinstance(row, dict):
            continue
        status = str(row.get("status", "")).upper()
        if status == "OPEN":
            open_count += 1
        elif status == "AUDITED" and isinstance(row.get("won"), bool):
            audited.append(row)

    wins = sum(1 for row in audited if row["won"])
    predicted_probabilities = []
    net_results = []
    regimes = {}
    for row in audited:
        try:
            probability = float(row.get("pred_win_prob", 0.0) or 0.0)
            if probability > 1.0:
                probability /= 100.0
            net_r = float(row.get("net_r", 0.0) or 0.0)
        except (TypeError, ValueError):
            continue
        if not (0.0 <= probability <= 1.0) or not math.isfinite(net_r):
            continue
        predicted_probabilities.append(probability)
        net_results.append(net_r)
        regime = str(row.get("regime", "UNKNOWN") or "UNKNOWN")[:32]
        group = regimes.setdefault(regime, {"n": 0, "wins": 0, "net_r": 0.0})
        group["n"] += 1
        group["wins"] += int(row["won"])
        group["net_r"] += net_r

    regime_summary = [
        {
            "regime": name,
            "n": values["n"],
            "win_rate_pct": round(values["wins"] / values["n"] * 100.0, 1),
            "net_r": round(values["net_r"], 3),
        }
        for name, values in sorted(regimes.items(), key=lambda item: (-item[1]["n"], item[0]))[:5]
    ]
    insight = {
        "open_forecasts": open_count,
        "audited_forecasts": len(audited),
        "win_rate_pct": round(wins / len(audited) * 100.0, 1) if audited else None,
        "avg_predicted_win_pct": round(
            sum(predicted_probabilities) / len(predicted_probabilities) * 100.0,
            1,
        ) if predicted_probabilities else None,
        "avg_net_r": round(sum(net_results) / len(net_results), 3) if net_results else None,
        "by_regime": regime_summary,
    }
    return json.dumps(insight, ensure_ascii=False, separators=(",", ":"))

def query_gemini_with_fallback(prompt):
    """Queries Gemini with the configured model fallback order using native curl."""
    api_key = get_api_key()
    if not api_key:
        return "FAILED_ALL_MODELS: GEMINI_API_KEY is not configured", "NONE"
    api_host = "generativelanguage." + "googleapis." + "com"
    last_err = ""
    for model_name in FALLBACK_MODELS:
        url = f"https://{api_host}/v1beta/models/{model_name}:generateContent"
        try:
            data = _curl_post_json(
                url,
                {"contents": [{"parts": [{"text": prompt}]}]},
                {"x-goog-api-key": api_key},
            )
            candidates = data.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts:
                    return str(parts[0].get("text", "")), model_name
            last_err = f"{model_name} returned no candidate text"
        except (OSError, subprocess.TimeoutExpired, RuntimeError, ValueError, TypeError) as err:
            last_err = f"{model_name}: {type(err).__name__}: {err}"
    return f"FAILED_ALL_MODELS: {last_err}", "NONE"


def propose_technical_patch(issue, target_file):
    """Requests a minimal exact-text patch using only a redacted diagnostic, never source code."""
    if not get_api_key():
        raise RuntimeError("Gemini API key is not configured")
    if not isinstance(issue, dict):
        raise TypeError("issue must be a dictionary")
    target_name = os.path.basename(str(target_file or "").strip())
    if not target_name.endswith(".py"):
        raise ValueError("target_file must be a Python file")
    service_name = _redact_autofix_diagnostic(issue.get("target_service", ""))
    error_snippet = _redact_autofix_diagnostic(issue.get("error_snippet", ""))
    prompt = (
        "Propose one minimal Python text replacement for this technical issue. "
        "No repository source is provided: do not invent a full file. "
        "Return only JSON with keys target_file, old_text, new_text, explanation. "
        "old_text must be a short exact existing snippet that can be uniquely replaced; "
        "new_text must be the replacement. Do not add imports, functions, or unrelated code.\n"
        f"target_file: {target_name}\n"
        f"target_service: {service_name}\n"
        f"diagnostic: {error_snippet}\n"
    )
    response_text, used_model = query_gemini_with_fallback(prompt)
    if used_model == "NONE":
        raise RuntimeError(response_text[:500])
    cleaned_response = response_text.strip()
    if cleaned_response.startswith("```"):
        response_lines = cleaned_response.splitlines()
        if response_lines and response_lines[-1].strip().startswith("```"):
            cleaned_response = "\n".join(response_lines[1:-1]).strip()
    try:
        patch = json.loads(cleaned_response)
    except json.JSONDecodeError as err:
        raise ValueError(f"Gemini returned invalid patch JSON: {err}") from err
    if not isinstance(patch, dict):
        raise ValueError("Gemini patch response must be a JSON object")
    if os.path.basename(str(patch.get("target_file", ""))) != target_name:
        raise ValueError("Gemini patch targeted a different file")
    old_text = patch.get("old_text")
    new_text = patch.get("new_text")
    if not isinstance(old_text, str) or not isinstance(new_text, str):
        raise ValueError("Gemini patch requires string old_text and new_text")
    if not old_text.strip() or not new_text.strip() or old_text == new_text:
        raise ValueError("Gemini patch must contain a non-empty change")
    if len(old_text) > 4000 or len(new_text) > 4000:
        raise ValueError("Gemini patch exceeds the 4000-character replacement limit")
    return {
        "target_file": target_name,
        "old_text": old_text,
        "new_text": new_text,
        "explanation": _redact_autofix_diagnostic(patch.get("explanation", ""))[:1000],
        "model": used_model,
    }


def run_evolution_cycle():
    """Wykonuje cykl ewolucji AI: czytanie raportu 24h, zapytanie LLM, test Walk-Forward i zapis."""
    os.makedirs("evolution_backups", exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")

    # Kopia zapasowa biezacych plikow
    for fn in ("tuner_state.json", "meta_brain_weights.json", JOURNAL_FILE):
        if os.path.exists(fn):
            shutil.copy2(fn, f"evolution_backups/{ts}_{fn}")

    # Zbior danych do testu
    rows = []
    for f in ("cfd_live_history.json", "market_shadow_lab.json", "wild_market_lab.json"):
        if os.path.exists(f):
            try:
                rows.extend(json.load(open(f, encoding="utf-8")))
            except Exception:
                pass

    (wf_ok, wfd), (mc_ok, mcd) = wf.run_purged_walk_forward(rows), wf.run_monte_carlo_stress(rows)
    passed = bool(wf_ok and mc_ok and mcd.get("pass_pct", 0) >= 85.0)

    # Wczytanie raport_24h_dla_ai.txt jesli istnieje
    rep_24h_snippet = ""
    if os.path.exists(RAPORT_24H_FILE):
        try:
            rep_raw = open(RAPORT_24H_FILE, encoding="utf-8", errors="ignore").read()
            rep_24h_snippet = rep_raw[:1200]
        except Exception:
            pass

    tuner_raw = open("tuner_state.json", encoding="utf-8").read() if os.path.exists("tuner_state.json") else "{}"
    prompt = (
        "Przeanalizuj poniższy raport 24H oraz stan tunera i zaproponuj mikro-korektę parametrów (JSON: hypothesis, changes, why):\n"
        f"--- RAPORT 24H SNIPPET ---\n{rep_24h_snippet}\n"
        f"--- TUNER STATE ---\n{tuner_raw}\n"
        f"--- ANONYMIZED FORECAST LEDGER INSIGHTS ---\n{_load_forecast_ledger_insights()}\n"
    )

    llm_txt, used_model = query_gemini_with_fallback(prompt)
    entry = (
        f"\n### [{ts}] KTO: {used_model} | Egzamin: OOS={wfd.get('oos_net_r', 0):+.2f}R "
        f"MC={mcd.get('pass_pct', 0):.0f}% ({'WDROZONO' if passed else 'ODRZUCONO'})\n"
        f"{llm_txt[:800]}\n"
    )

    try:
        with open(JOURNAL_FILE, "a", encoding="utf-8") as jf:
            jf.write(entry)
    except Exception:
        pass

    send_tg(
        f"🧬 <b>AI EWOLUCJA ({ts})</b>\n"
        f"Model: <code>{used_model}</code>\n"
        f"Status: {'✅ WDROŻONO' if passed else '🛡️ BRAK ZMIAN (odrzucono po testach)'}\n"
        f"OOS: <code>{wfd.get('oos_net_r', 0):+.2f}R</code> | MC: <code>{mcd.get('pass_pct', 0):.0f}%</code>"
    )
    return {"ts": ts, "model": used_model, "passed": passed, "oos_r": wfd.get("oos_net_r", 0)}

if __name__ == "__main__":
    run_evolution_cycle()


