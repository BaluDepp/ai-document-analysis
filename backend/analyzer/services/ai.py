"""AI provider wrapper. Works with free OpenAI-compatible services (Groq, Gemini, Ollama, OpenRouter,
anything with /chat/completions) and with Anthropic. API keys only ever live on the server (.env)."""
import json
import logging
import re
import time

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

SETUP_HINTS = {
    "groq": "Get a free key at https://console.groq.com/keys and set AI_API_KEY in backend/.env",
    "gemini": "Get a free key at https://aistudio.google.com/apikey and set AI_API_KEY in backend/.env",
    "openrouter": "Get a free key at https://openrouter.ai/keys and set AI_API_KEY in backend/.env",
    "anthropic": "Set AI_API_KEY (or ANTHROPIC_API_KEY) in backend/.env",
}

PREFERRED_MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "openai/gpt-oss-20b", "openai/gpt-oss-120b",
                    "qwen/qwen3-32b", "gemini-2.5-flash", "gemini-2.0-flash", "llama3.2", "llama3.1"]
_NOT_CHAT = ("whisper", "guard", "tts", "embed", "orpheus", "transcrib", "moderation", "vision", "image", "safeguard")
RETRY_DELAYS = (2, 5, 10)   # seconds to wait between retries when the provider is overloaded (5xx)
_model_override = {}   # (base_url, configured model) -> working model discovered after a 404

class AIError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.message, self.status = message, status

def complete(system, messages, max_tokens=2000, json_mode=False):
    """Send a chat request and return the text reply."""
    provider = settings.AI_PROVIDER
    if provider != "ollama" and not settings.AI_API_KEY:
        hint = SETUP_HINTS.get(provider, "Set AI_API_KEY in backend/.env")
        raise AIError(f"AI is not configured (provider: {provider}). {hint}, then restart the server.", 503)
    if provider != "anthropic" and not settings.AI_BASE_URL:
        raise AIError(f"Unknown AI_PROVIDER '{provider}'. Use groq, gemini, ollama, openrouter or anthropic, "
                      "or set AI_BASE_URL and AI_MODEL for another OpenAI-compatible service.", 503)
    text = _anthropic(system, messages, max_tokens) if provider == "anthropic" else _openai_compatible(system, messages, max_tokens, json_mode)
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()   # reasoning models (e.g. Qwen) add this
    if not text:
        raise AIError("The AI returned an empty response. Please try again.")
    return text

def _error_text(r):
    try:
        e = r.json().get("error", r.json())
        return (e.get("message") if isinstance(e, dict) else str(e)) or ""
    except Exception:
        return (r.text or "")[:200]

def _list_models(base, headers):
    try:
        r = httpx.get(base.rstrip("/") + "/models", headers=headers, timeout=30.0)
        if r.status_code != 200:
            return []
        data = r.json().get("data") or r.json().get("models") or []
        return [str(m.get("id") or m.get("name", "")).removeprefix("models/") for m in data if isinstance(m, dict)]
    except Exception:
        return []

def _pick_model(available, failed):
    ok = [m for m in available if m and m != failed and not any(w in m.lower() for w in _NOT_CHAT)]
    for pref in PREFERRED_MODELS:
        if pref in ok:
            return pref
    return ok[0] if ok else None

def _openai_compatible(system, messages, max_tokens, json_mode):
    base = settings.AI_BASE_URL
    url = base.rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if settings.AI_API_KEY:
        headers["Authorization"] = f"Bearer {settings.AI_API_KEY}"
    payload = {"model": _model_override.get((base, settings.AI_MODEL), settings.AI_MODEL), "max_tokens": max_tokens, "temperature": 0.3,
               "messages": [{"role": "system", "content": system}, *messages]}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    waited = tried_other = tried_fallback = False
    tries = 0
    while True:
        try:
            r = httpx.post(url, json=payload, headers=headers, timeout=300.0)
        except httpx.ConnectError:
            if settings.AI_PROVIDER == "ollama":
                raise AIError("Could not reach Ollama. Install it from https://ollama.com, make sure it is running, "
                              f"and run: ollama pull {settings.AI_MODEL}", 502)
            raise AIError("Could not reach the AI service. Check your internet connection.", 502)
        except httpx.TimeoutException:
            raise AIError("The AI service took too long to respond. Try again, or use a smaller/faster model.", 504)

        if r.status_code == 429 and not waited:                       # free tiers: per-minute limits
            wait = _retry_after(r)
            if wait is not None and wait <= 30:
                waited = True; time.sleep(wait + 1); continue
        if r.status_code == 400 and "response_format" in payload:      # model doesn't support JSON mode
            payload.pop("response_format"); continue
        if r.status_code == 404 and not tried_other:                   # model unavailable: find one that works
            available = _list_models(base, headers)
            alt = _pick_model(available, payload["model"])
            if alt:
                logger.warning("Model %s not available; switching to %s", payload["model"], alt)
                _model_override[(base, settings.AI_MODEL)] = payload["model"] = alt
                tried_other = True; continue
        if r.status_code in (500, 502, 503, 504):                      # provider overloaded: retry, then fallback model
            if tries < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[tries]); tries += 1; continue
            fb = settings.AI_FALLBACK_MODEL
            if fb and fb != payload["model"] and not tried_fallback:
                logger.warning("Model %s is overloaded; trying fallback %s", payload["model"], fb)
                payload["model"] = fb; tried_fallback = True; tries = 0; continue
        break

    if r.status_code in (401, 403):
        raise AIError("The AI service rejected your API key. Check AI_API_KEY in backend/.env.", 503)
    if r.status_code == 404:
        avail = ", ".join(_list_models(base, headers)[:12])
        raise AIError(f"The AI service says: \"{_error_text(r) or 'not found'}\" (model '{payload['model']}'). "
                      + (f"Models your key can use: {avail}. Set AI_MODEL in backend/.env to one of them." if avail
                         else "Check AI_PROVIDER, AI_BASE_URL and AI_MODEL in backend/.env."), 503)
    if r.status_code == 429:
        raise AIError("The free AI limit was reached. Wait a minute and try again.", 429)
    if r.status_code in (500, 502, 503, 504):
        raise AIError(f"The AI service is busy right now (error {r.status_code}). This is usually temporary: wait a minute "
                      "and try again, or set AI_FALLBACK_MODEL (or switch AI_PROVIDER) in backend/.env.", 503)
    if r.status_code >= 400:
        logger.warning("AI error %s: %s", r.status_code, r.text[:300])
        detail = _error_text(r)
        raise AIError(f"The AI service returned an error ({r.status_code}){': ' + detail[:160] if detail else ''}.", 502)
    try:
        return r.json()["choices"][0]["message"]["content"] or ""
    except (ValueError, KeyError, IndexError, TypeError):
        raise AIError("The AI service returned an unexpected response.", 502)

def _retry_after(r):
    try:
        return float(r.headers.get("retry-after", ""))
    except ValueError:
        return None

def _anthropic(system, messages, max_tokens):
    try:
        import anthropic
    except ImportError:
        raise AIError("Run: pip install -r requirements-anthropic.txt to use the Anthropic provider.", 503)
    client = anthropic.Anthropic(api_key=settings.AI_API_KEY, timeout=180.0)
    try:
        resp = client.messages.create(model=settings.AI_MODEL, max_tokens=max_tokens, system=system, messages=messages)
    except anthropic.AuthenticationError:
        raise AIError("The Anthropic API key was rejected. Check AI_API_KEY in backend/.env.", 503)
    except anthropic.RateLimitError:
        raise AIError("The AI service is rate-limited right now. Please wait a moment and retry.", 429)
    except anthropic.APIConnectionError:
        raise AIError("Could not reach the Anthropic API. Check your internet connection.", 502)
    except anthropic.APIStatusError as e:
        raise AIError(f"The AI service returned an error ({e.status_code}). Check your API credit and model name.", 502)
    return "".join(getattr(b, "text", "") for b in resp.content)

def parse_json(raw):
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object")
    return json.loads(raw[start:end + 1])

def complete_json(system, prompt, max_tokens=4000):
    for _ in range(2):
        raw = complete(system, [{"role": "user", "content": prompt}], max_tokens, json_mode=True)
        try:
            return parse_json(raw)
        except ValueError:
            continue
    raise AIError("The AI returned an unreadable response. Please try again, or use a larger model.")
