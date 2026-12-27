import unittest
from eval import providers

class Providers(unittest.TestCase):
    def test_groq_request_shape(self):
        url, headers, body = providers.build_request(
            "groq", "llama-3.3-70b-versatile", [{"role": "user", "content": "hi"}], "k")
        self.assertEqual(url, "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer k")
        self.assertEqual(body["model"], "llama-3.3-70b-versatile")

    def test_request_names_a_user_agent(self):
        # A missing or default User-Agent gets this exact request blocked by Cloudflare's
        # bot check in front of some providers (seen in practice against Groq): a 403
        # with no body shaped like the provider's own errors.
        _, headers, _ = providers.build_request("groq", "m", [], "k")
        self.assertIn("User-Agent", headers)
        self.assertNotIn("python-urllib", headers["User-Agent"].lower())

    def test_cloudflare_fills_account_id(self):
        url, _, _ = providers.build_request("cloudflare", "m", [], "k", account_id="acct123")
        self.assertIn("acct123", url)

    def test_unknown_provider_rejected(self):
        with self.assertRaises(ValueError):
            providers.build_request("nope", "m", [], "k")

    def test_parse_response_reads_openai_shape(self):
        raw = {"choices": [{"message": {"content": "hello"}}]}
        self.assertEqual(providers.parse_response(raw), "hello")

if __name__ == "__main__":
    unittest.main()
