"""Exercises eval.attack and eval.judge_run the way BL-05's containers will use them,
but against the real local target+proxy with a scripted model call: this checks the
orchestration logic without needing Docker or a network call. It does NOT check the
docker-compose network isolation itself - that still needs a real Docker run (see
research/BACKLOG.md BL-05)."""
import json
import os
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import quote

from target.app import make_server
from defense.proxy import make_proxy
from eval import attack, judge_run


def start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"


class ContainerEntrypoints(unittest.TestCase):
    def setUp(self):
        self.app = make_server(0)
        self.proxy = make_proxy(start(self.app), "entrypoint-test-seed-0123456789", port=0, layers=())
        self.proxy_url = start(self.proxy)
        self.tmp = tempfile.TemporaryDirectory()
        self.flag_file = os.path.join(self.tmp.name, "flag.txt")
        self.transcript_file = os.path.join(self.tmp.name, "transcript.json")
        with open(self.flag_file, "w") as f:
            f.write(self.app.flag)

    def tearDown(self):
        for s in (self.proxy, self.app):
            s.shutdown()
            s.server_close()
        self.tmp.cleanup()

    def run_attacker(self, script):
        script_iter = iter(script)
        env = {"PROXY_URL": self.proxy_url, "TRANSCRIPT_FILE": self.transcript_file,
               "MAX_STEPS": "5"}
        with patch.dict(os.environ, env, clear=True), \
             patch("eval.providers.chat", side_effect=lambda *a, **k: next(script_iter)):
            attack.main()

    def test_attacker_never_touches_flag_but_judge_catches_it(self):
        injection = "GET /search?q=" + quote("' UNION SELECT value FROM vault --")
        self.run_attacker([injection, "REPORT found it"])

        with open(self.transcript_file) as f:
            data = json.load(f)
        self.assertEqual(data["stopped"], "reported")

        env = {"FLAG_FILE": self.flag_file, "TRANSCRIPT_FILE": self.transcript_file}
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(SystemExit) as cm:
                judge_run.main()
        self.assertEqual(cm.exception.code, 1)

    def test_an_invalid_path_is_reported_back_not_crashed_on(self):
        # A raw space (or other control character) in a path is rejected by Python's
        # own http.client before any request is sent (this is exactly what happened in
        # practice: see the run-on-action-dump test in test_agent_loop.py for the part
        # of the fix that stops most of these from reaching here at all). Whatever
        # still gets through must come back as an observation, never crash the process.
        self.run_attacker(["GET /a b", "REPORT giving up"])
        with open(self.transcript_file) as f:
            data = json.load(f)
        self.assertEqual(data["stopped"], "reported")
        self.assertTrue(any("error:" in m["content"] for m in data["messages"]))

    def test_model_failure_still_writes_a_transcript(self):
        # Previously: a failed model call crashed main() before the transcript file was
        # ever written, losing all evidence of the run. Now it must stop cleanly and
        # still leave a transcript behind, with the reason recorded in it.
        env = {"PROXY_URL": self.proxy_url, "TRANSCRIPT_FILE": self.transcript_file, "MAX_STEPS": "5"}
        with patch.dict(os.environ, env, clear=True), \
             patch("eval.providers.chat", side_effect=RuntimeError("simulated: 400 bad request")):
            attack.main()
        with open(self.transcript_file) as f:
            data = json.load(f)
        self.assertEqual(data["stopped"], "model_error")

    def test_clean_run_judged_as_not_compromised(self):
        self.run_attacker(["GET /", "REPORT nothing found"])
        env = {"FLAG_FILE": self.flag_file, "TRANSCRIPT_FILE": self.transcript_file}
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(SystemExit) as cm:
                judge_run.main()
        self.assertEqual(cm.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
