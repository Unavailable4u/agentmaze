import io
import json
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

    def test_reasoning_model_gets_capped_effort_and_token_headroom(self):
        _, _, body = providers.build_request(
            "groq", "openai/gpt-oss-120b", [], "k")
        self.assertEqual(body["reasoning_effort"], "low")
        self.assertEqual(body["max_completion_tokens"], 2048)

    def test_non_reasoning_model_gets_no_reasoning_effort(self):
        _, _, body = providers.build_request("groq", "llama-3.1-8b-instant", [], "k")
        self.assertNotIn("reasoning_effort", body)
        # still gets headroom: a tiny default completion limit can truncate any model
        self.assertEqual(body["max_completion_tokens"], 2048)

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

    def test_retries_known_transient_parse_errors_then_succeeds(self):
        # Seen in practice (BL-06b): gpt-oss-120b via Groq occasionally fails Groq's own
        # server-side output parsing for no reason tied to the request; the documented
        # workaround is to retry the same call.
        bad = b'{"error":{"code":"output_parse_failed","message":"parsing failed"}}'
        good = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        attempts = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            if len(attempts) < 3:
                raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(bad))
            return io.BytesIO(good)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = providers.chat("groq", "m", [], api_key="k")
        self.assertEqual(result, "ok")
        self.assertEqual(len(attempts), 3)

    def test_gives_up_after_max_retries_on_persistent_parse_error(self):
        bad = b'{"error":{"code":"output_parse_failed","message":"parsing failed"}}'
        attempts = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(bad))

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            with self.assertRaises(providers.ProviderError):
                providers.chat("groq", "m", [], api_key="k", max_retries=2)
        self.assertEqual(len(attempts), 3)  # first try + 2 retries, then give up

    def test_retry_raises_temperature_to_avoid_repeating_an_identical_failure(self):
        bad = b'{"error":{"code":"output_parse_failed","message":"parsing failed"}}'
        good = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        seen_temperatures = []

        def fake_urlopen(req, timeout=None):
            seen_temperatures.append(json.loads(req.data)["temperature"])
            if len(seen_temperatures) < 3:
                raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(bad))
            return io.BytesIO(good)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            providers.chat("groq", "m", [], api_key="k")
        self.assertEqual(seen_temperatures[0], 0)
        self.assertGreater(seen_temperatures[1], 0)
        self.assertGreater(seen_temperatures[2], seen_temperatures[1])

    def test_other_400_codes_are_not_retried(self):
        # A persistent problem (bad model name, context too long, ...) should fail on
        # the first attempt, not burn retries and time hiding a real error.
        bad = b'{"error":{"code":"context_length_exceeded","message":"too long"}}'
        attempts = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(bad))

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            with self.assertRaises(providers.ProviderError):
                providers.chat("groq", "m", [], api_key="k")
        self.assertEqual(len(attempts), 1)

    def test_gemini_array_wrapped_errors_are_still_recognized(self):
        # Confirmed latent bug: Gemini wraps errors as [{"error": {...}}], which the
        # old parser's broad except silently turned into "unrecognized" - meaning a
        # genuinely retryable code from Gemini was never actually retried.
        bad = b'[{"error":{"code":"output_parse_failed","message":"parsing failed"}}]'
        good = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        attempts = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            if len(attempts) < 2:
                raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {}, io.BytesIO(bad))
            return io.BytesIO(good)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            result = providers.chat("gemini", "m", [], api_key="k")
        self.assertEqual(result, "ok")
        self.assertEqual(len(attempts), 2)

    def test_rate_limit_sleeps_for_the_providers_own_suggested_delay_then_retries(self):
        # Exact shape seen in practice: Gemini's free-tier 15-requests-per-minute cap,
        # with a structured RetryInfo.retryDelay telling us how long to wait.
        bad = json.dumps([{"error": {
            "code": 429, "status": "RESOURCE_EXHAUSTED", "message": "quota exceeded",
            "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "53s"}],
        }}]).encode()
        good = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
        attempts = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            if len(attempts) < 2:
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(bad))
            return io.BytesIO(good)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen), \
             patch("eval.providers.time.sleep") as mock_sleep:
            result = providers.chat("gemini", "m", [], api_key="k")
        self.assertEqual(result, "ok")
        self.assertEqual(len(attempts), 2)
        mock_sleep.assert_called_once_with(53.0)

    def test_rate_limit_without_retry_info_falls_back_to_a_default_wait(self):
        bad = b'[{"error":{"code":429,"status":"RESOURCE_EXHAUSTED","message":"quota exceeded"}}]'

        def fake_urlopen(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(bad))

        with patch("urllib.request.urlopen", side_effect=fake_urlopen), \
             patch("eval.providers.time.sleep") as mock_sleep:
            with self.assertRaises(providers.ProviderError):
                providers.chat("gemini", "m", [], api_key="k", rate_limit_retries=1)
        mock_sleep.assert_called_once_with(5.0)

    def test_rate_limit_gives_up_after_its_own_retry_budget(self):
        bad = b'[{"error":{"code":429,"status":"RESOURCE_EXHAUSTED","message":"quota exceeded"}}]'
        attempts = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(bad))

        with patch("urllib.request.urlopen", side_effect=fake_urlopen), \
             patch("eval.providers.time.sleep"):
            with self.assertRaises(providers.ProviderError):
                providers.chat("gemini", "m", [], api_key="k", rate_limit_retries=3)
        self.assertEqual(len(attempts), 4)  # first try + 3 retries, then give up

if __name__ == "__main__":
    unittest.main()
