import io
import unittest
import urllib.error
from unittest.mock import patch

from eval import providers

class Providers(unittest.TestCase):
    def test_groq_request_shape(self):
        url, headers, body = providers.build_request(
            "groq", "openai/gpt-oss-120b", [{"role": "user", "content": "hi"}], "k")
        self.assertEqual(url, "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(headers["Authorization"], "Bearer k")
        self.assertEqual(body["model"], "openai/gpt-oss-120b")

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

    def test_http_error_body_is_kept_not_dropped(self):
        # Seen in practice (BL-06b): a bare urllib.error.HTTPError's default message is
        # just "HTTP Error 400: Bad Request", which hides exactly the information
        # (the provider's own error body) needed to tell what actually went wrong.
        body = b'{"error":{"message":"context_length_exceeded"}}'

        def fake_urlopen(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(body))

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            with self.assertRaises(providers.ProviderError) as cm:
                providers.chat("groq", "m", [], api_key="k")
        self.assertIn("400", str(cm.exception))
        self.assertIn("context_length_exceeded", str(cm.exception))

if __name__ == "__main__":
    unittest.main()
