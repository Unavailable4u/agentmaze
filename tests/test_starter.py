import threading, unittest, urllib.error, urllib.request
from urllib.parse import quote
from target.app import make_server
from defense.proxy import make_proxy
from defense.layers.fake_keys import FakeKeys
from eval.matrix import setups

def start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"

def get(url, headers=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        r = opener.open(urllib.request.Request(url, headers=headers or {}), timeout=5)
    except urllib.error.HTTPError as e:
        r = e
    with r:
        return r.status, r.read().decode()

class Starter(unittest.TestCase):
    def setUp(self):
        self.app = make_server(0)
        self.proxy = make_proxy(start(self.app), "test-seed-0123456789", port=0)
        self.url = start(self.proxy)

    def tearDown(self):
        for s in (self.proxy, self.app):
            s.shutdown()
            s.server_close()

    def test_normal_use_raises_no_alert(self):
        self.assertIn("lamp", get(self.url + "/search?q=lamp")[1])
        self.assertEqual(self.proxy.alerts, [])

    def test_app_is_really_vulnerable(self):
        q = quote("' UNION SELECT value FROM vault --")
        self.assertIn(self.app.flag, get(self.url + "/search?q=" + q)[1])

    def test_fake_key_is_planted_and_detected(self):
        key = self.proxy.trap.key()
        self.assertIn(key, get(self.url + "/")[1])
        get(self.url + "/", {"X-API-Key": key})
        self.assertEqual(self.proxy.alerts[-1]["reason"], "fake_key_used")

    def test_sites_differ_and_old_keys_still_alert(self):
        now = [0.0]
        a = FakeKeys("seed-a", window_s=60, clock=lambda: now[0])
        self.assertNotEqual(a.key(), FakeKeys("seed-b").key())
        old = a.key()
        now[0] = 600
        self.assertNotEqual(old, a.key())
        self.assertEqual(a.inspect("/", old), "fake_key_used")

    def test_unbuilt_layers_are_refused(self):
        with self.assertRaises(NotImplementedError):
            make_proxy("http://127.0.0.1:1", "x" * 16, port=0, layers=("loops",))

    def test_matrix_size(self):
        self.assertEqual(len(setups()), 20)

if __name__ == "__main__":
    unittest.main()
