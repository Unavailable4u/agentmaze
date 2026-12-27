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


ENDPOINTS = {
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "cloudflare": "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions",
}


def build_request(provider: str, model: str, messages: list, api_key: str, account_id: str = ""):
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
    body = {"model": model, "messages": messages, "temperature": 0}
    return url, headers, body


def parse_response(raw: dict) -> str:
    # All three providers return the OpenAI chat-completions response shape.
    return raw["choices"][0]["message"]["content"]


def chat(provider: str, model: str, messages: list, api_key: str = None, account_id: str = None, timeout: int = 60) -> str:
    api_key = api_key or os.environ[f"{provider.upper()}_API_KEY"]
    account_id = account_id if account_id is not None else os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    url, headers, body = build_request(provider, model, messages, api_key, account_id)
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return parse_response(json.loads(res.read()))
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise ProviderError(f"{provider} HTTP {e.code}: {detail[:2000]}") from e
