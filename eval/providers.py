"""Minimal OpenAI-compatible chat client (standard library only, no extra packages).

Covers the three free-tier providers used for the attack agent's model: Groq, Gemini
(its OpenAI-compatible endpoint) and Cloudflare Workers AI. build_request/parse_response
are pure functions so they are tested without a network call; chat() does the one
network call, pointed only at whichever provider is configured.
"""
import json
import os
import urllib.error
import urllib.request


class ProviderError(Exception):
    """A model API call did not succeed. str(error) includes the body the provider
    sent back, which is usually the fastest way to tell what actually went wrong
    (context length exceeded, rate limit, content policy, a bad model name, ...) -
    a bare urllib.error.HTTPError's default message is just the status line and
    throws that information away."""


# gpt-oss models use their own internal "channel" output format, and Groq's own
# server-side parsing of that format sometimes fails on a single generation for no
# reason tied to our request - this is reported widely against gpt-oss on Groq and the
# documented workaround everywhere it's discussed is simply to retry the same request.
# tool_use_failed and json_validate_failed are the same family of failure; we don't use
# tool calling, but keep them in case Groq's routing still produces one internally.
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
    body = {"model": model, "messages": messages, "temperature": temperature}
    return url, headers, body


def parse_response(raw: dict) -> str:
    # All three providers return the OpenAI chat-completions response shape.
    return raw["choices"][0]["message"]["content"]


def _error_code(detail: str):
    try:
        return json.loads(detail).get("error", {}).get("code")
    except (ValueError, AttributeError):
        return None


def chat(provider: str, model: str, messages: list, api_key: str = None, account_id: str = None,
         timeout: int = 60, max_retries: int = 2) -> str:
    api_key = api_key or os.environ[f"{provider.upper()}_API_KEY"]
    account_id = account_id if account_id is not None else os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    for attempt in range(max_retries + 1):
        # Seen in practice (BL-06b): at temperature 0 the model is close to
        # deterministic, so retrying the IDENTICAL request after an output_parse_failed
        # just reproduces the identical failure (confirmed: the same error recurred
        # across all 3 attempts for one turn). Nudging the temperature up only on a
        # retry breaks that loop without giving up the temperature-0 default that makes
        # a normal, successful run reproducible.
        temperature = 0 if attempt == 0 else min(0.3 * attempt, 1.0)
        url, headers, body = build_request(provider, model, messages, api_key, account_id,
                                            temperature=temperature)
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return parse_response(json.loads(res.read()))
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            error = ProviderError(f"{provider} HTTP {e.code}: {detail[:2000]}")
            if _error_code(detail) not in RETRYABLE_ERROR_CODES or attempt == max_retries:
                raise error from e
            # else: one more try, at a higher temperature this time
