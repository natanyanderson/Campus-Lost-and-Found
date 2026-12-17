import os
import tempfile
import unittest
from pathlib import Path
from datetime import date

tmp = tempfile.TemporaryDirectory()
os.environ["CAMPUS_DB"] = str(Path(tmp.name) / "test.db")
from app import app, get_db_connection, init_db


class Workflow(unittest.TestCase):
    def setUp(self):
        path = Path(tmp.name) / (self._testMethodName + ".db")
        app.config.update(TESTING=True, DATABASE=path, STAFF_CODE="unit-test")
        init_db(path)
        self.client = app.test_client()
        self.client.get("/")

    def post(self, path, **values):
        with self.client.session_transaction() as s:
            values["token"] = s["token"]
        return self.client.post(path, data=values, follow_redirects=True)

    def claim(self, email="student@example.org"):
        return self.post("/claim/2", claimant_name="Student", claimant_email=email,
                         proof="Private sticker inside")

    def test_pages_and_seed(self):
        init_db(app.config["DATABASE"])
        for path in ["/", "/items", "/search", "/report", "/claim/1", "/staff",
                     "/static/site.css", "/static/items.svg", "/static/icons.svg", "/static/campus.svg"]:
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
        with app.app_context():
            self.assertEqual(get_db_connection().execute("SELECT count(*) FROM items").fetchone()[0], 3)

    def test_report_search(self):
        r = self.post("/report", name="Key ring", description="<b>Silver</b>",
                      date_found=date.today().isoformat(), location="Library")
        self.assertIn(b"Item reported", r.data)
        for word in ["KEy", "silver", "library"]:
            r = self.client.get("/search?query=" + word)
            self.assertIn(b"/claim/4", r.data)
            self.assertIn(b"&lt;b&gt;", r.data)
        self.assertIn(b"No items found", self.client.get("/search?query=zzzzz").data)
        r = self.client.get("/items?sort=oldest")
        self.assertLess(r.data.index(b"/claim/3"), r.data.index(b"/claim/4"))

    def test_review(self):
        self.assertIn(b"Claim submitted", self.claim().data)
        self.assertIn(b"already pending", self.claim().data)
        self.claim("other@example.org")
        for path in ["/staff", "/", "/items", "/claim/2"]:
            self.assertNotIn(b"Private sticker", self.client.get(path).data)
        self.assertEqual(self.post("/staff", id=1, decision="approved").status_code, 403)
        self.assertIn(b"Private sticker", self.post("/staff", code="unit-test").data)
        r = self.post("/staff", id=1, decision="approved")
        self.assertIn(b"Rejected", r.data)
        self.assertIn(b"Approved", r.data)
        self.assertEqual(self.claim().status_code, 404)
        self.assertNotIn(b"/claim/2", self.client.get("/items").data)
        self.assertEqual(self.post("/staff", id=2, decision="approved").status_code, 409)
        self.post("/staff", logout="yes")
        self.assertNotIn(b"Private sticker", self.client.get("/staff").data)

    def test_rejection(self):
        self.claim()
        self.post("/staff", code="unit-test")
        self.post("/staff", id=1, decision="rejected")
        self.assertEqual(self.client.get("/claim/2").status_code, 200)

    def test_validation(self):
        self.assertEqual(self.client.post("/report").status_code, 400)
        self.assertEqual(self.client.get("/claim/999").status_code, 404)
        self.assertEqual(self.claim("bad").status_code, 400)
        for day in ["9999-12-31", "bad"]:
            self.assertEqual(self.post("/report", name="Hat", description="Green",
                             date_found=day, location="Gym").status_code, 400)
