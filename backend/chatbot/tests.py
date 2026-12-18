import shutil, tempfile
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from analyzer.services import ai
from analyzer.tests import TEXT

TMP = tempfile.mkdtemp()
SEEN = []

def recording(system, messages, max_tokens=2000, **kw):
    SEEN.append((system, messages)); return "Mock answer."

@override_settings(MEDIA_ROOT=TMP)
class ChatTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass(); shutil.rmtree(TMP, ignore_errors=True)

    def login(self, email):
        r = self.client.post("/api/auth/register/", {"email": email, "password": "StrongPass#2026"})
        self.client.credentials(HTTP_AUTHORIZATION="Token " + r.data["token"])

    def doc(self, text=TEXT):
        r = self.client.post("/api/documents/", {"file": SimpleUploadedFile("s.txt", text.encode())}, format="multipart")
        self.client.post(f"/api/documents/{r.data['id']}/process/")
        return r.data["id"]

    def test_rag_chat_flow_and_history(self):
        self.login("a@example.com"); d = self.doc(); SEEN.clear()
        with patch.object(ai, "complete", recording):
            r = self.client.post(f"/api/chat/{d}/", {"message": "What happens in the chloroplasts?"}, format="json")
            self.assertEqual(r.status_code, 201, r.data)
            self.assertEqual(r.data["assistant_message"]["content"], "Mock answer.")
            self.assertTrue(r.data["assistant_message"]["sources"])
            self.client.post(f"/api/chat/{d}/", {"message": "explain simpler"}, format="json")
        system, msgs = SEEN[0]
        self.assertIn("Photosynthesis", msgs[-1]["content"])           # retrieved context reached the model
        self.assertIn("couldn't find that in the document", system)    # grounding rule present
        system2, msgs2 = SEEN[1]
        self.assertEqual([m["role"] for m in msgs2], ["user", "assistant", "user"])   # follow-up keeps context
        hist = self.client.get(f"/api/chat/{d}/").data["messages"]
        self.assertEqual([m["role"] for m in hist], ["user", "assistant", "user", "assistant"])
        self.assertEqual(self.client.delete(f"/api/chat/{d}/").status_code, 204)
        self.assertEqual(self.client.get(f"/api/chat/{d}/").data["messages"], [])

    def test_retrieval_picks_relevant_chunk(self):
        self.login("a@example.com")
        text = ("Mitochondria produce ATP through cellular respiration in animal cells. " * 30) + "\n\n" + \
               ("The Treaty of Versailles was signed in 1919 ending the First World War. " * 30)
        d = self.doc(text); SEEN.clear()
        with patch.object(ai, "complete", recording):
            self.client.post(f"/api/chat/{d}/", {"message": "When was the Treaty of Versailles signed?"}, format="json")
        ctx = SEEN[0][1][-1]["content"]
        self.assertIn("Versailles", ctx)

    def test_sessions_are_separate_per_document(self):
        self.login("a@example.com"); d1, d2 = self.doc(), self.doc()
        with patch.object(ai, "complete", recording):
            self.client.post(f"/api/chat/{d1}/", {"message": "hello there"}, format="json")
        self.assertEqual(len(self.client.get(f"/api/chat/{d1}/").data["messages"]), 2)
        self.assertEqual(len(self.client.get(f"/api/chat/{d2}/").data["messages"]), 0)

    def test_security_and_validation(self):
        self.login("a@example.com"); d = self.doc()
        self.client.credentials()
        self.assertEqual(self.client.get(f"/api/chat/{d}/").status_code, 401)
        self.login("b@example.com")
        self.assertEqual(self.client.get(f"/api/chat/{d}/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/chat/{d}/", {"message": "hi"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/chat/{d}/").status_code, 404)
        self.login("a2@example.com"); d2 = self.doc()
        self.assertEqual(self.client.post(f"/api/chat/{d2}/", {"message": "  "}, format="json").status_code, 400)
        with override_settings(AI_PROVIDER="groq", AI_API_KEY=""):
            r = self.client.post(f"/api/chat/{d2}/", {"message": "hi"}, format="json")
        self.assertEqual(r.status_code, 503); self.assertIn("AI_API_KEY", r.data["error"])
        self.assertEqual(len(self.client.get(f"/api/chat/{d2}/").data["messages"]), 0)   # failed turn not saved

    def test_general_mode_allows_open_conversation(self):
        self.login("a@example.com"); d = self.doc(); SEEN.clear()
        with patch.object(ai, "complete", recording):
            self.client.post(f"/api/chat/{d}/", {"message": "What is the capital of France?"}, format="json")
            self.client.post(f"/api/chat/{d}/", {"message": "What is the capital of France?", "mode": "general"}, format="json")
            bad = self.client.post(f"/api/chat/{d}/", {"message": "hi", "mode": "hack"}, format="json")
        strict, open_ = SEEN[0][0], SEEN[1][0]
        self.assertIn("couldn't find that in the document", strict)
        self.assertNotIn("General knowledge, not from your document", strict)       # default stays document-only
        self.assertIn("General knowledge, not from your document", open_)
        self.assertIn("answer helpfully from your own knowledge", open_)
        self.assertEqual(bad.status_code, 400)

    def test_sources_only_shown_when_document_was_used(self):
        self.login("a@example.com"); d = self.doc()
        replies = {"doc": "Plants convert light.", "general": "*General knowledge, not from your document*\n\nParis.",
                   "missing": "I couldn\u2019t find that in the document."}
        got = {}
        for key, text in replies.items():
            with patch.object(ai, "complete", lambda *a, _t=text, **k: _t):
                r = self.client.post(f"/api/chat/{d}/", {"message": "tell me about photosynthesis chloroplasts", "mode": "general"}, format="json")
            got[key] = r.data["assistant_message"]["sources"]
        self.assertTrue(got["doc"]); self.assertEqual(got["general"], []); self.assertEqual(got["missing"], [])

    def test_current_time_from_device_is_given_to_the_ai(self):
        self.login("t@example.com"); d = self.doc(); SEEN.clear()
        with patch.object(ai, "complete", recording):
            self.client.post(f"/api/chat/{d}/", {"message": "what is the time now?", "mode": "general",
                             "client_time": "Friday, December 18, 2026 at 12:34:56 PM GMT+5:30",
                             "timezone": "Asia/Calcutta"}, format="json")
            self.client.post(f"/api/chat/{d}/", {"message": "and the date?"}, format="json")   # no time sent: server clock
        self.assertIn("12:34:56 PM GMT+5:30", SEEN[0][0])
        self.assertIn("Asia/Calcutta", SEEN[0][0])
        self.assertIn("Current date and time on the student's device", SEEN[1][0])
