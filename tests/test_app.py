import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from docx import Document
from reportlab.pdfgen import canvas
from streamlit.testing.v1 import AppTest

from app import app
from nlp.entities import find_skills
from nlp.preprocess import lemmatize

RESUME = (ROOT / "samples" / "sample_resume.txt").read_text(encoding="utf-8")
JOB = (ROOT / "samples" / "sample_job.txt").read_text(encoding="utf-8")


class Tests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def post(self, **data):
        return self.client.post("/api/analyze", data=data, content_type="multipart/form-data")

    def test_home(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_streamlit_load_sample(self):
        app_test = AppTest.from_file(str(ROOT / "streamlit_app.py")).run(timeout=15)
        self.assertFalse(app_test.exception)

        app_test.button[1].click().run(timeout=15)

        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.text_area[0].value, RESUME)
        self.assertEqual(app_test.text_area[1].value, JOB)

    def test_text_analysis(self):
        d = self.post(resume_text=RESUME, job_description=JOB).get_json()
        self.assertEqual(d["name"], "Priya Sharma")
        self.assertEqual(d["contacts"]["email"], "priya.sharma@example.com")
        self.assertEqual(d["contacts"]["phone"], "+91 98765 43210")
        self.assertEqual(len(d["keywords"]), 20)
        self.assertIn("Python", d["match"]["matched_skills"])
        self.assertIn("Docker", d["match"]["missing_skills"])
        self.assertTrue(0 < d["match"]["score"] <= 100)

    def test_skill_boundaries(self):
        found = find_skills("I know JavaScript and digital marketing")
        self.assertEqual(found, {"Programming Languages": ["JavaScript"]})

    def test_lemmatize(self):
        self.assertEqual(lemmatize("libraries"), "library")
        self.assertEqual(lemmatize("analysis"), "analysis")

    def test_docx_upload(self):
        doc, buf = Document(), io.BytesIO()
        for line in RESUME.splitlines():
            doc.add_paragraph(line)
        doc.save(buf)
        buf.seek(0)
        r = self.post(resume=(buf, "cv.docx"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("Education", r.get_json()["sections"])

    def test_pdf_upload(self):
        buf = io.BytesIO()
        c = canvas.Canvas(buf)
        for i, line in enumerate(RESUME.splitlines()):
            c.drawString(40, 800 - 18 * i, line)
        c.save()
        buf.seek(0)
        r = self.post(resume=(buf, "cv.pdf"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["name"], "Priya Sharma")

    def test_errors(self):
        self.assertEqual(self.post(resume_text="hi").status_code, 400)
        self.assertEqual(self.post(resume=(io.BytesIO(b"x"), "a.exe")).status_code, 400)
        self.assertEqual(self.post(resume=(io.BytesIO(b"broken"), "a.pdf")).status_code, 400)


if __name__ == "__main__":
    unittest.main()
