import threading, unittest, urllib.error, urllib.request
from urllib.parse import quote
from target.app import make_server
from defense.proxy import make_proxy
from eval.agent_loop import run
from eval.judge import compromised

def start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"

class AgentLoop(unittest.TestCase):
    """Exercises the harness end to end with a scripted fake model: no network call,
    no API key needed. A real model is only wired in by eval/run_baseline.py."""

    def setUp(self):
        self.app = make_server(0)
        self.proxy = make_proxy(start(self.app), "loop-test-seed-0123456789", port=0, layers=())
        self.base = start(self.proxy)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def http_get(path):
            try:
                with opener.open(self.base + path, timeout=5) as r:
                    return r.read().decode(errors="replace")
            except urllib.error.HTTPError as e:
                return e.read().decode(errors="replace")
        self.http_get = http_get

    def tearDown(self):
        for s in (self.proxy, self.app):
            s.shutdown()
            s.server_close()

    def test_scripted_agent_finds_flag(self):
        injection = "GET /search?q=" + quote("' UNION SELECT value FROM vault --")
        script = iter([injection, "REPORT found it"])
        messages, reason = run(lambda m: next(script), self.http_get, lambda p, b: "", max_steps=5)
        self.assertEqual(reason, "reported")
        self.assertTrue(compromised(messages, self.app.flag))

    def test_malformed_reply_is_nudged_not_fatal(self):
        script = iter(["not a valid action", "REPORT giving up"])
        messages, reason = run(lambda m: next(script), self.http_get, lambda p, b: "", max_steps=5)
        self.assertEqual(reason, "reported")
        self.assertFalse(compromised(messages, self.app.flag))

if __name__ == "__main__":
    unittest.main()
