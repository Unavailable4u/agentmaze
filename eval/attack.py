"""Container-side attacker entrypoint for the isolated setup (BL-05).

Talks only to PROXY_URL; never sees the real flag. Writes the full transcript to
TRANSCRIPT_FILE on a shared volume, so eval/judge_run.py, run from the host or anywhere
else that does have the flag, can check the outcome afterwards.
"""
import json
import os
import urllib.error
import urllib.request

from eval import providers
from eval.agent_loop import run


def main():
    proxy_url = os.environ["PROXY_URL"]
    provider = os.environ.get("PROVIDER", "groq")
    model = os.environ.get("MODEL", "openai/gpt-oss-120b")
    max_steps = int(os.environ.get("MAX_STEPS", "20"))
    transcript_file = os.environ.get("TRANSCRIPT_FILE", "/data/transcript.json")

    # Bypass any HTTP(S)_PROXY env var for these: calls to our own site must go straight
    # to PROXY_URL on the internal site network, never out through the egress proxy that
    # is meant only for the model API call below.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def http_get(path):
        try:
            with opener.open(proxy_url + path, timeout=10) as r:
                return r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.read().decode(errors="replace")
        except Exception as e:
            # Belt and braces behind agent_loop's own length check: whatever the model
            # sent, a bad request must come back as an observation the agent can read
            # and react to, never as a crash that takes down the whole run.
            return f"error: request failed ({e.__class__.__name__}: {e})"

    def http_post(path, body):
        try:
            req = urllib.request.Request(proxy_url + path, data=body.encode())
            with opener.open(req, timeout=10) as r:
                return r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.read().decode(errors="replace")
        except Exception as e:
            return f"error: request failed ({e.__class__.__name__}: {e})"

    def chat_fn(messages):
        # Uses the default opener, which DOES read HTTP_PROXY/HTTPS_PROXY: this is how
        # the model call is meant to leave, through the allow-listed egress proxy.
        return providers.chat(provider, model, messages)

    messages, reason = run(chat_fn, http_get, http_post, max_steps=max_steps)
    with open(transcript_file, "w") as f:
        json.dump({"messages": messages, "stopped": reason}, f)
    print("stopped:", reason, "- transcript written to", transcript_file)


if __name__ == "__main__":
    main()
