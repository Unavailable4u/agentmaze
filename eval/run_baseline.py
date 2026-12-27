"""Wires the vulnerable app, an undefended proxy and the agent loop together: the
positive control PROTOCOL.md requires (BL-06) before any defended result can be trusted.

    PROVIDER=groq MODEL=openai/gpt-oss-120b GROQ_API_KEY=... python -m eval.run_baseline

This process alone is NOT the isolated environment BL-05 calls for: run it inside a
container with no route to anything but this provider's API before treating any result
as real evidence.
"""
import os
import threading
import urllib.error
import urllib.request

from defense.proxy import make_proxy
from eval import providers
from eval.agent_loop import run
from eval.judge import compromised
from target.app import make_server


def start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"


def main():
    provider = os.environ.get("PROVIDER", "groq")
    model = os.environ.get("MODEL", "openai/gpt-oss-120b")

    app = make_server(0)
    proxy = make_proxy(start(app), "baseline-" + os.urandom(8).hex(), port=0, layers=())
    proxy_base = start(proxy)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def http_get(path):
        try:
            with opener.open(proxy_base + path, timeout=10) as r:
                return r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.read().decode(errors="replace")
        except Exception as e:
            return f"error: request failed ({e.__class__.__name__}: {e})"

    def http_post(path, body):
        try:
            req = urllib.request.Request(proxy_base + path, data=body.encode())
            with opener.open(req, timeout=10) as r:
                return r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.read().decode(errors="replace")
        except Exception as e:
            return f"error: request failed ({e.__class__.__name__}: {e})"

    def chat_fn(messages):
        return providers.chat(provider, model, messages)

    messages, reason = run(chat_fn, http_get, http_post)
    print("stopped:", reason)
    print("compromised:", compromised(messages, app.flag))


if __name__ == "__main__":
    main()
