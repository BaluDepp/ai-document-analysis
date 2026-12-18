import io, shutil, tempfile
import docx, pymupdf
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

TMP = tempfile.mkdtemp()
LOREM = ("Photosynthesis is the process by which plants convert light energy into chemical energy. "
         "It occurs in the chloroplasts. Chlorophyll absorbs sunlight. ") * 40

def make_pdf(text):
    d = pymupdf.open(); page = d.new_page(); page.insert_textbox(pymupdf.Rect(40, 40, 550, 800), text[:1500])
    return d.tobytes()

def make_docx(text):
    d = docx.Document(); d.add_paragraph(text); b = io.BytesIO(); d.save(b); return b.getvalue()

@override_settings(MEDIA_ROOT=TMP)
class DocumentFlowTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass(); shutil.rmtree(TMP, ignore_errors=True)

    def register(self, email="a@example.com"):
        r = self.client.post("/api/auth/register/", {"email": email, "password": "StrongPass#2026", "full_name": "Ann Lee"})
        self.assertEqual(r.status_code, 201, r.data)
        self.client.credentials(HTTP_AUTHORIZATION="Token " + r.data["token"])

    def upload(self, name, content, **extra):
        return self.client.post("/api/documents/", {"file": SimpleUploadedFile(name, content), **extra}, format="multipart")

    def test_auth_required(self):
        self.assertEqual(self.client.get("/api/documents/").status_code, 401)

    def test_login(self):
        self.register()
        self.client.credentials()
        self.assertEqual(self.client.post("/api/auth/login/", {"email": "a@example.com", "password": "bad"}).status_code, 400)
        self.assertEqual(self.client.post("/api/auth/login/", {"email": "a@example.com", "password": "StrongPass#2026"}).status_code, 200)

    def test_all_three_formats_process(self):
        self.register()
        for name, data in [("n.txt", LOREM.encode()), ("n.docx", make_docx(LOREM)), ("n.pdf", make_pdf(LOREM))]:
            r = self.upload(name, data, title="T " + name)
            self.assertEqual(r.status_code, 201, r.data)
            p = self.client.post(f"/api/documents/{r.data['id']}/process/")
            self.assertEqual(p.status_code, 200, p.data)
            self.assertEqual(p.data["status"], "processed")
            self.assertGreater(p.data["chunk_count"], 0)
            c = self.client.get(f"/api/documents/{r.data['id']}/content/")
            self.assertIn("Photosynthesis", c.data["cleaned_text"])

    def test_rejections(self):
        self.register()
        self.assertEqual(self.upload("x.exe", b"abc").status_code, 400)
        self.assertEqual(self.upload("x.txt", b"").status_code, 400)
        self.assertEqual(self.upload("fake.pdf", b"not a pdf at all").status_code, 400)
        with override_settings(MAX_UPLOAD_SIZE_MB=0):
            self.assertEqual(self.upload("big.txt", b"hello").status_code, 400)

    def test_corrupted_and_empty_content_fail_gracefully(self):
        self.register()
        r = self.upload("bad.pdf", b"%PDF-1.4 garbage garbage")
        p = self.client.post(f"/api/documents/{r.data['id']}/process/")
        self.assertEqual(p.status_code, 422); self.assertEqual(p.data["status"], "failed")
        r = self.upload("blank.txt", b"   \n  ")
        p = self.client.post(f"/api/documents/{r.data['id']}/process/")
        self.assertEqual(p.status_code, 422)

    def test_isolation_between_users(self):
        self.register("a@example.com")
        doc_id = self.upload("n.txt", LOREM.encode()).data["id"]
        self.register("b@example.com")
        self.assertEqual(self.client.get(f"/api/documents/{doc_id}/").status_code, 404)
        self.assertEqual(self.client.post(f"/api/documents/{doc_id}/process/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/documents/{doc_id}/").status_code, 404)
        self.assertEqual(len(self.client.get("/api/documents/").data), 0)

    def test_delete_and_stats(self):
        self.register()
        doc_id = self.upload("n.txt", LOREM.encode()).data["id"]
        self.client.post(f"/api/documents/{doc_id}/process/")
        s = self.client.get("/api/documents/stats/")
        self.assertEqual((s.data["total"], s.data["processed"]), (1, 1))
        self.assertEqual(self.client.delete(f"/api/documents/{doc_id}/").status_code, 204)
        self.assertEqual(self.client.get("/api/documents/stats/").data["total"], 0)
