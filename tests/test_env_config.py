import unittest
from unittest.mock import patch

from target.app import _env_config as target_env_config
from defense.proxy import _env_config as proxy_env_config


class TargetEnvConfig(unittest.TestCase):
    def test_defaults(self):
        with patch.dict("os.environ", {}, clear=True):
            cfg = target_env_config()
        self.assertEqual(cfg, {"host": "127.0.0.1", "port": 8001, "flag_file": ""})

    def test_overrides(self):
        env = {"HOST": "0.0.0.0", "PORT": "9001", "FLAG_FILE": "/data/flag.txt"}
        with patch.dict("os.environ", env, clear=True):
            cfg = target_env_config()
        self.assertEqual(cfg, {"host": "0.0.0.0", "port": 9001, "flag_file": "/data/flag.txt"})


class ProxyEnvConfig(unittest.TestCase):
    def test_defaults_match_old_single_process_behavior(self):
        with patch.dict("os.environ", {}, clear=True):
            cfg = proxy_env_config()
        self.assertEqual(cfg["layers"], ("fake_keys",))
        self.assertEqual(cfg["host"], "127.0.0.1")
        self.assertEqual(cfg["port"], 8000)
        self.assertEqual(cfg["upstream"], "http://127.0.0.1:8001")

    def test_empty_layers_means_no_defense(self):
        with patch.dict("os.environ", {"LAYERS": ""}, clear=True):
            cfg = proxy_env_config()
        self.assertEqual(cfg["layers"], ())

    def test_layers_list_is_split_and_trimmed(self):
        with patch.dict("os.environ", {"LAYERS": "fake_keys, loops ,fake_keys"}, clear=True):
            cfg = proxy_env_config()
        self.assertEqual(cfg["layers"], ("fake_keys", "loops", "fake_keys"))

    def test_container_overrides(self):
        env = {"HOST": "0.0.0.0", "PORT": "8080", "UPSTREAM": "http://target:8001",
               "SITE_SEED": "x" * 20, "ROTATION": "fast", "LOG_PATH": "/data/alerts.jsonl"}
        with patch.dict("os.environ", env, clear=True):
            cfg = proxy_env_config()
        self.assertEqual(cfg["upstream"], "http://target:8001")
        self.assertEqual(cfg["rotation"], "fast")


if __name__ == "__main__":
    unittest.main()
