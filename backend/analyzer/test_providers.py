import httpx
from unittest.mock import patch
from django.test import SimpleTestCase, override_settings
from analyzer.services import ai

def resp(status=200, json=None, headers=None):
    return httpx.Response(status, json=json, headers=headers, request=httpx.Request("POST", "http://x"))

OK = {"choices": [{"message": {"content": "<think>hmm</think>Hello!"}}]}

@override_settings(AI_PROVIDER="groq", AI_API_KEY="gsk_test", AI_BASE_URL="https://api.groq.com/openai/v1", AI_MODEL="llama-3.3-70b-versatile")
class ProviderTests(SimpleTestCase):
    def test_request_shape_and_think_tags_stripped(self):
        with patch("httpx.post", return_value=resp(json=OK)) as post:
            out = ai.complete("sys", [{"role": "user", "content": "hi"}], 100, json_mode=True)
        self.assertEqual(out, "Hello!")
        args, kw = post.call_args
        self.assertEqual(args[0], "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(kw["headers"]["Authorization"], "Bearer gsk_test")
        self.assertEqual(kw["json"]["messages"][0], {"role": "system", "content": "sys"})
        self.assertEqual(kw["json"]["response_format"], {"type": "json_object"})

    def test_json_mode_falls_back_when_unsupported(self):
        with patch("httpx.post", side_effect=[resp(400, {"error": "x"}), resp(json=OK)]) as post:
            self.assertEqual(ai.complete("s", [{"role": "user", "content": "hi"}], json_mode=True), "Hello!")
        self.assertNotIn("response_format", post.call_args.kwargs["json"])

    def test_error_messages(self):
        cases = [(401, "rejected"), (429, "limit"), (400, "error (400)")]
        for code, word in cases:
            with patch("httpx.post", return_value=resp(code, {"error": "x"})), patch("time.sleep"):
                with self.assertRaises(ai.AIError) as c:
                    ai.complete("s", [{"role": "user", "content": "hi"}])
            self.assertIn(word, c.exception.message, code)

    def test_short_rate_limit_waits_and_retries(self):
        with patch("httpx.post", side_effect=[resp(429, {}, {"retry-after": "2"}), resp(json=OK)]), patch("time.sleep") as sl:
            self.assertEqual(ai.complete("s", [{"role": "user", "content": "hi"}]), "Hello!")
        sl.assert_called_once()

    def test_missing_key_gives_setup_hint(self):
        with override_settings(AI_API_KEY=""):
            with self.assertRaises(ai.AIError) as c:
                ai.complete("s", [])
        self.assertIn("console.groq.com/keys", c.exception.message)

    @override_settings(AI_PROVIDER="ollama", AI_API_KEY="", AI_BASE_URL="http://localhost:11434/v1", AI_MODEL="llama3.2")
    def test_ollama_needs_no_key_and_explains_when_not_running(self):
        with patch("httpx.post", return_value=resp(json=OK)) as post:
            ai.complete("s", [{"role": "user", "content": "hi"}])
        self.assertNotIn("Authorization", post.call_args.kwargs["headers"])
        with patch("httpx.post", side_effect=httpx.ConnectError("refused")):
            with self.assertRaises(ai.AIError) as c:
                ai.complete("s", [{"role": "user", "content": "hi"}])
        self.assertIn("ollama pull llama3.2", c.exception.message)

    def test_404_switches_to_an_available_model(self):
        ai._model_override.clear()
        models = {"data": [{"id": "whisper-large-v3"}, {"id": "llama-3.1-8b-instant"}, {"id": "llama-3.3-70b-versatile"}]}
        with patch("httpx.post", side_effect=[resp(404, {"error": {"message": "model_not_found"}}), resp(json=OK)]) as post, \
             patch("httpx.get", return_value=resp(json=models)):
            out = ai.complete("s", [{"role": "user", "content": "hi"}])
        self.assertEqual(out, "Hello!")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "llama-3.1-8b-instant")   # skipped the one that failed
        ai._model_override.clear()

    def test_404_with_no_alternative_shows_real_reason_and_models(self):
        ai._model_override.clear()
        with patch("httpx.post", return_value=resp(404, {"error": {"message": "model blocked for org"}})), \
             patch("httpx.get", return_value=resp(json={"data": [{"id": "llama-3.3-70b-versatile"}]})):
            with self.assertRaises(ai.AIError) as c:
                ai.complete("s", [{"role": "user", "content": "hi"}])
        self.assertIn("model blocked for org", c.exception.message)
        self.assertIn("llama-3.3-70b-versatile", c.exception.message)
        ai._model_override.clear()

    def test_overloaded_503_retries_then_succeeds(self):
        with patch("httpx.post", side_effect=[resp(503, {"error": {"message": "high demand"}}), resp(503, {}), resp(json=OK)]) as post, \
             patch("time.sleep") as sl:
            self.assertEqual(ai.complete("s", [{"role": "user", "content": "hi"}]), "Hello!")
        self.assertEqual(post.call_count, 3)
        self.assertEqual([c.args[0] for c in sl.call_args_list], [2, 5])

    @override_settings(AI_FALLBACK_MODEL="backup-model")
    def test_overloaded_falls_back_to_second_model(self):
        down = resp(503, {"error": {"message": "high demand"}})
        with patch("httpx.post", side_effect=[down, down, down, down, resp(json=OK)]) as post, patch("time.sleep"):
            self.assertEqual(ai.complete("s", [{"role": "user", "content": "hi"}]), "Hello!")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "backup-model")

    @override_settings(AI_FALLBACK_MODEL="")
    def test_overloaded_forever_gives_friendly_message(self):
        with patch("httpx.post", return_value=resp(503, {"error": {"message": "high demand"}})), patch("time.sleep"):
            with self.assertRaises(ai.AIError) as c:
                ai.complete("s", [{"role": "user", "content": "hi"}])
        self.assertIn("busy right now", c.exception.message)
