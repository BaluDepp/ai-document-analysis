import json, shutil, tempfile
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from analyzer.services import ai
from documents.services.embeddings import _hash_embed

TMP = tempfile.mkdtemp()
TEXT = ("Photosynthesis is the process by which plants convert light energy into chemical energy. "
        "It occurs in the chloroplasts. Chlorophyll absorbs sunlight. ") * 5 + \
       "\n\n" + ("The French Revolution began in 1789 and transformed French society and politics. " * 8) * 5

FAKE = {
    "summary": "A short summary.\n\nSecond paragraph.",
    "topics": [{"name": "Photosynthesis", "description": "How plants make energy."}],
    "key_points": ["Plants convert light to chemical energy.", "It happens in chloroplasts."],
    "study_questions": [{"question": "What is photosynthesis?", "answer": "Light to chemical energy."}],
    "mcqs": [
        {"question": "Where does it occur?", "options": ["Nucleus", "Chloroplasts", "Mitochondria", "Ribosome"], "correct": "B", "explanation": "Chloroplasts."},
        {"question": "Broken one", "options": ["a", "b"], "correct": "A", "explanation": "x"},   # dropped: only 2 options
    ],
}

def fake_complete(system, messages, max_tokens=2000, **kw):
    last = messages[-1]["content"]
    if "Analyze the document" in last:
        return "```json\n" + json.dumps(FAKE) + "\n```"          # fenced JSON must be tolerated
    if "Explain this topic" in last:
        return "## Photosynthesis\nExplained."
    return "Answer based on: " + last[-60:]

@override_settings(MEDIA_ROOT=TMP, ANALYSIS_RUN_SYNC=True)
class AnalyzerTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass(); shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        self.login("a@example.com")

    def login(self, email):
        r = self.client.post("/api/auth/register/", {"email": email, "password": "StrongPass#2026"})
        self.client.credentials(HTTP_AUTHORIZATION="Token " + r.data["token"])

    def make_doc(self, processed=True):
        r = self.client.post("/api/documents/", {"file": SimpleUploadedFile("s.txt", TEXT.encode())}, format="multipart")
        if processed:
            self.client.post(f"/api/documents/{r.data['id']}/process/")
        return r.data["id"]

    def test_hash_embeddings_rank_relevant_chunk_first(self):
        docs = ["Chlorophyll in chloroplasts absorbs sunlight for photosynthesis.", "The revolution overthrew the monarchy in France."]
        q = _hash_embed(["how do plants use sunlight?"])[0]
        sims = [sum(a * b for a, b in zip(q, v)) for v in _hash_embed(docs)]
        self.assertGreater(sims[0], sims[1])

    def test_analysis_flow(self):
        doc = self.make_doc()
        with patch.object(ai, "complete", fake_complete):
            r = self.client.post(f"/api/documents/{doc}/analyze/")
        self.assertEqual(r.status_code, 202)
        a = self.client.get(f"/api/documents/{doc}/analysis/").data
        self.assertEqual(a["status"], "completed")
        self.assertIn("short summary", a["summary"])
        self.assertEqual(len(a["mcqs"]), 1)            # malformed MCQ discarded
        self.assertEqual(a["mcqs"][0]["correct"], "B")
        self.assertEqual(len(a["study_questions"]), 1)
        self.assertEqual(self.client.get(f"/api/documents/{doc}/").data["analysis_status"], "completed")

    def test_requires_processing_and_key(self):
        doc = self.make_doc(processed=False)
        self.assertEqual(self.client.post(f"/api/documents/{doc}/analyze/").status_code, 409)
        doc2 = self.make_doc()
        with override_settings(AI_PROVIDER="groq", AI_API_KEY=""):
            self.client.post(f"/api/documents/{doc2}/analyze/")
        a = self.client.get(f"/api/documents/{doc2}/analysis/").data
        self.assertEqual(a["status"], "failed")
        self.assertIn("AI_API_KEY", a["error_message"])

    def test_bad_json_from_ai_fails_gracefully(self):
        doc = self.make_doc()
        with patch.object(ai, "complete", lambda *a, **k: "I cannot do that"):
            self.client.post(f"/api/documents/{doc}/analyze/")
        a = self.client.get(f"/api/documents/{doc}/analysis/").data
        self.assertEqual(a["status"], "failed")

    def test_explain_and_cache(self):
        doc = self.make_doc()
        calls = []
        def counting(system, messages, max_tokens=2000, **kw):
            calls.append(1); return fake_complete(system, messages, max_tokens)
        with patch.object(ai, "complete", counting):
            r1 = self.client.post(f"/api/documents/{doc}/explain/", {"topic": "Photosynthesis"}, format="json")
            r2 = self.client.post(f"/api/documents/{doc}/explain/", {"topic": "photosynthesis"}, format="json")
        self.assertEqual(r1.data["explanation"], r2.data["explanation"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.client.post(f"/api/documents/{doc}/explain/", {"topic": ""}, format="json").status_code, 400)

    def test_other_user_cannot_access(self):
        doc = self.make_doc()
        self.login("b@example.com")
        for method, url in [("get", f"/api/documents/{doc}/analysis/"), ("post", f"/api/documents/{doc}/analyze/"),
                            ("post", f"/api/documents/{doc}/explain/")]:
            self.assertEqual(getattr(self.client, method)(url).status_code, 404, url)
