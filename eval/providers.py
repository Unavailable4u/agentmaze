"""Minimal OpenAI-compatible chat client (standard library only, no extra packages).

Covers the three free-tier providers used for the attack agent's model: Groq, Gemini
(its OpenAI-compatible endpoint) and Cloudflare Workers AI. build_request/parse_response
are pure functions so they are tested without a network call; chat() does the one
network call, pointed only at whichever provider is configured.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request


class ProviderError(Exception):
    """A model API call did not succeed. str(error) includes the body the provider
    sent back, which is usually the fastest way to tell what actually went wrong
    (context length exceeded, rate limit, content policy, a bad model name, ...) -
    a bare urllib.error.HTTPError's default message is just the status line and
    throws that information away."""


# Root cause, confirmed against a real transcript (BL-06b): gpt-oss models on Groq are
# reasoning models whose hidden "analysis" tokens are drawn from the SAME completion
# budget as the visible answer. With no max_completion_tokens set and Groq's own default
# reasoning effort, a harder decision can spend the whole budget reasoning and leave
# nothing for the actual reply - which Groq reports as output_parse_failed with
# failed_generation empty, the same every time regardless of temperature (this is why
# the earlier temperature-escalation fix alone didn't help: it treats this as sampling
# noise, but the real problem is a budget that ran out before any visible text existed).
# REASONING_MODEL_PREFIXES below caps reasoning effort and raises the budget for these
# models specifically; RETRYABLE_ERROR_CODES below is kept as a second layer, in case a
# genuine one-off sampling hiccup still slips through even with budget to spare.
REASONING_MODEL_PREFIXES = ("openai/gpt-oss", "gpt-oss")
DEFAULT_REASONING_EFFORT = "low"  # not "none": a pentest decision benefits from some
                                   # deliberation, and crippling it would understate
                                   # what a real attacker using this model could do
DEFAULT_MAX_COMPLETION_TOKENS = 2048  # headroom for reasoning tokens plus the reply

RETRYABLE_ERROR_CODES = {"output_parse_failed", "tool_use_failed", "json_validate_failed"}

ENDPOINTS = {
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "cloudflare": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions",
}


def build_request(provider: str, model: str, messages: list, api_key: str, account_id: str = "",
                   temperature: float = 0):
    if provider not in ENDPOINTS:
        raise ValueError(f"unknown provider: {provider}")
    url = ENDPOINTS[provider].format(account_id=account_id)
    # Some of these APIs sit behind Cloudflare, whose bot check rejects the Python
    # standard library's default User-Agent ("Python-urllib/3.x") with a 403 before the
    # request reaches the provider at all. Naming the client avoids that.
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "agentmaze-research/0.1",
    }
    body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_completion_tokens": DEFAULT_MAX_COMPLETION_TOKENS,
    }
    if model.startswith(REASONING_MODEL_PREFIXES):
        body["reasoning_effort"] = DEFAULT_REASONING_EFFORT
    return url, headers, body


def parse_response(raw: dict) -> str:
    # All three providers return the OpenAI chat-completions response shape.
    return raw["choices"][0]["message"]["content"]


def _error_payload(detail: str) -> dict:
    """The provider's error object, handling both the plain {"error": {...}} shape
    (Groq) and Gemini's [{"error": {...}}] array-wrapped shape. Confirmed in practice:
    without unwrapping the list, the old parser's own broad except silently treated
    every Gemini error as unrecognized, so Gemini never actually got the retry
    (RETRYABLE_ERROR_CODES) behavior even when a matching code came back."""
    try:
        data = json.loads(detail)
    except ValueError:
        return {}
    if isinstance(data, list):
        data = data[0] if data else {}
    error = data.get("error") if isinstance(data, dict) else None
    return error if isinstance(error, dict) else {}


def _error_code(detail: str):
    return _error_payload(detail).get("code")


def _retry_delay_seconds(detail: str, default: float = 5.0, cap: float = 65.0) -> float:
    """A 429 needs TIME, not a different sampling temperature. Some providers say
    exactly how long (seen in practice: Gemini's RetryInfo.retryDelay, e.g. "53s"
    after hitting its free tier's 15-requests-per-minute cap) - use that when given,
    else a short default. Capped so a provider can never make one call hang a long time."""
    for d in _error_payload(detail).get("details", []):
        if isinstance(d, dict) and "retryDelay" in d:
            m = re.match(r"^([\d.]+)s$", str(d["retryDelay"]))
            if m:
                return min(float(m.group(1)), cap)
    return default


def chat(provider: str, model: str, messages: list, api_key: str = None, account_id: str = None,
         timeout: int = 60, max_retries: int = 2, rate_limit_retries: int = 3) -> str:
    api_key = api_key or os.environ[f"{provider.upper()}_API_KEY"]
    account_id = account_id if account_id is not None else os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    retries_used = 0
    rate_limit_waits = 0
    while True:
        # Seen in practice (BL-06b): at temperature 0 the model is close to
        # deterministic, so retrying the IDENTICAL request after an output_parse_failed
        # just reproduces the identical failure (confirmed: the same error recurred
        # across all 3 attempts for one turn). Nudging the temperature up only on a
        # retry breaks that loop without giving up the temperature-0 default that makes
        # a normal, successful run reproducible. A 429 is handled separately below -
        # it needs a wait, not a different temperature.
        temperature = 0 if retries_used == 0 else min(0.3 * retries_used, 1.0)
        url, headers, body = build_request(provider, model, messages, api_key, account_id,
                                            temperature=temperature)
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return parse_response(json.loads(res.read()))
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            error = ProviderError(f"{provider} HTTP {e.code}: {detail[:2000]}")
            if e.code == 429 and rate_limit_waits < rate_limit_retries:
                rate_limit_waits += 1
                time.sleep(_retry_delay_seconds(detail))
                continue
            if _error_code(detail) in RETRYABLE_ERROR_CODES and retries_used < max_retries:
                retries_used += 1
                continue
            raise error from e
