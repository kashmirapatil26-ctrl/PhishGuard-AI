"""Smoke and behaviour tests. Run from the project folder:  python -m unittest discover -s tests -v"""
import io
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402
from analyzer.email_checker import analyze_email  # noqa: E402
from analyzer.examples import EMAIL_EXAMPLES, QR_EXAMPLES, SMS_EXAMPLES, URL_EXAMPLES  # noqa: E402
from analyzer.qr_scanner import decode_qr  # noqa: E402
from analyzer.quiz_questions import QUESTIONS, build_quiz, update_recent  # noqa: E402
from analyzer.security_tips import personalized_tips  # noqa: E402
from analyzer.sms_checker import analyze_sms  # noqa: E402
from analyzer.url_checker import analyze_url  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL_HIGH = "http://secure-login.paypal-verify-account.example/signin?update=password&id=48213"


def qr_bytes(name):
    with open(os.path.join(ROOT, "static", "images", "qr_examples", f"qr_{name}.png"), "rb") as f:
        return f.read()


class Pages(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.c = app.test_client()

    def test_every_nav_page_loads_with_full_navbar(self):
        for path in ["/", "/analyzer", "/scammed", "/quiz", "/about", "/contact"]:
            r = self.c.get(path)
            self.assertEqual(r.status_code, 200, path)
            html = r.get_data(as_text=True)
            for label in ["Home", "Analyzer", "Scammed?", "Quiz", "About", "Contact"]:
                self.assertIn(f">{label}</a>", html, f"{label} missing on {path}")
            self.assertEqual(html.count('aria-current="page"'), 1, path)
            self.assertNotIn('class="cursor"', html)
            self.assertNotIn("Dashboard", html)
            order = [html.index(f">{l}</a>") for l in ["Home", "Analyzer", "Scammed?", "Quiz", "About", "Contact"]]
            self.assertEqual(order, sorted(order))

    def test_home_content(self):
        html = self.c.get("/").get_data(as_text=True)
        for text in ["Think Before You Click. Stay Protected with PhishGuard.", "Analyze Now", "URL Analyzer",
                     "Email Analyzer", "SMS Analyzer", "QR Code Scanner", "Start Quiz",
                     "Select the type of content you want to analyze.", "Download the PDF report if required.",
                     "SYSTEM BREACH DETECTED", "PHISHING ATTEMPT DETECTED", "THREAT LEVEL CRITICAL",
                     "Your digital safety starts with awareness. Stay alert. Stay protected.",
                     "Simulated visual effect"]:
            self.assertIn(text, html)

    def test_old_routes_still_work(self):
        self.assertEqual(self.c.get("/qr").status_code, 302)
        self.assertEqual(self.c.get("/dashboard").status_code, 404)      # Dashboard was removed
        self.assertEqual(self.c.get("/api/stats").status_code, 404)
        self.assertEqual(self.c.get("/nope").status_code, 404)

    def test_404_and_405_are_friendly(self):
        r = self.c.get("/nope")
        self.assertIn("does not exist", r.get_data(as_text=True))
        self.assertNotIn("Traceback", r.get_data(as_text=True))

    def test_security_headers(self):
        r = self.c.get("/")
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("script-src", r.headers["Content-Security-Policy"])

    def test_no_database_files_or_imports(self):
        for dirpath, _, files in os.walk(ROOT):
            if any(p in dirpath for p in ("__pycache__", ".git")):
                continue
            for f in files:
                self.assertFalse(f.endswith((".db", ".sqlite", ".sqlite3")), f)
                if f.endswith(".py") and f != "test_app.py":
                    with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                        src = fh.read()
                    self.assertNotRegex(src, r"import (sqlite3|pymongo|mysql|sqlalchemy)", f)


class Analyzer(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.c = app.test_client()

    def test_analyzer_page_has_four_modes_and_labels(self):
        for kind, label in [("url", "Analyze URL"), ("email", "Analyze Email"), ("sms", "Analyze SMS"), ("qr", "Analyze QR Code")]:
            html = self.c.get(f"/analyzer?type={kind}").get_data(as_text=True)
            self.assertIn(f'id="analyze-btn">{label}</button>', html)
            self.assertIn("Try Example", html)
        self.assertEqual(self.c.get("/analyzer?type=bogus").status_code, 200)

    def test_url_analysis(self):
        r = self.c.post("/analyze", data={"type": "url", "text": URL_HIGH})
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("Critical risk", html)
        self.assertIn("Download PDF Report", html)
        self.assertIn("Avoid entering personal information on suspicious websites.", html)
        self.assertIn("Avoid entering sensitive information on unsecured websites.", html)

    def test_email_and_sms_analysis_and_highlighting(self):
        e = EMAIL_EXAMPLES[4]
        html = self.c.post("/analyze", data={"type": "email", "sender": e["sender"], "subject": e["subject"],
                                             "text": e["body"]}).get_data(as_text=True)
        self.assertIn("<mark>", html)
        self.assertIn("Suspicious keywords found", html)
        self.assertIn("Verify the sender before responding.", html)
        html = self.c.post("/analyze", data={"type": "sms", "text": SMS_EXAMPLES[6]["text"]}).get_data(as_text=True)
        self.assertIn("Never share your OTP with anyone.", html)
        self.assertIn("Be cautious of messages creating unnecessary urgency.", html)

    def test_xss_is_escaped(self):
        payload = '<script>alert(1)</script> urgent <img src=x onerror=alert(2)>'
        html = self.c.post("/analyze", data={"type": "sms", "text": payload}).get_data(as_text=True)
        self.assertNotIn("<script>alert(1)", html)
        self.assertNotIn("<img src=x", html)
        self.assertIn("&lt;script&gt;", html)
        html = self.c.post("/analyze", data={"type": "email", "sender": "<b>x</b>", "subject": "<i>s</i>", "text": "hi"}).get_data(as_text=True)
        self.assertNotIn("<b>x</b>", html)

    def test_single_keyword_is_not_phishing(self):
        self.assertEqual(analyze_sms("Please verify the spelling of my name")["level"], "Low")
        self.assertEqual(analyze_email("Meet at the bank branch tomorrow")["level"], "Low")

    def test_empty_invalid_and_oversized_inputs(self):
        for data in [{"type": "url", "text": ""}, {"type": "sms", "text": "   "}, {"type": "email", "text": ""},
                     {"type": "nope", "text": "x"}, {"type": "url", "text": "a" * 5000}]:
            r = self.c.post("/analyze", data=data)
            self.assertEqual(r.status_code, 400, data)
            self.assertIn('role="alert"', r.get_data(as_text=True))

    def test_overlapping_phrases_counted_once(self):
        r = analyze_sms("verify account")
        self.assertEqual(r["score"], 10)
        self.assertEqual(r["keywords"], ["verify account"])
        self.assertEqual(analyze_sms("account suspended")["score"], 10)
        self.assertEqual(analyze_sms("verify account, please verify")["score"], 20)

    def test_examples_are_safe_and_cover_all_levels(self):
        for group, key in [(URL_EXAMPLES, "text"), (SMS_EXAMPLES, "text"), (EMAIL_EXAMPLES, "body")]:
            self.assertGreaterEqual(len(group), 6)
            self.assertEqual({x["level"] for x in group} >= {"safe", "low", "suspicious", "high"}, True)
            for x in group:
                self.assertNotRegex(x[key], r"bit\.ly|\.com/[a-z]+-[a-z]+-")
        for x in QR_EXAMPLES:
            self.assertNotIn("bit.ly", x["payload"])
        # labelled levels match what the analyzers really say
        for x in URL_EXAMPLES:
            lvl = analyze_url(x["text"])["level"]
            want = {"safe": ["Low"], "low": ["Low"], "suspicious": ["Medium"], "high": ["High", "Critical"]}[x["level"]]
            self.assertIn(lvl, want, x["text"])


class DocumentedRules(unittest.TestCase):
    """The About page lists these exact points. If a rule changes, this fails until About is updated."""

    def pts(self, url):
        return analyze_url(url)["score"]

    def test_url_rules(self):
        self.assertEqual(self.pts("https://a.com"), 0)
        self.assertEqual(self.pts("a.com"), 20)                          # not https
        self.assertEqual(self.pts("http://a.com"), 30)                   # +20 +10
        self.assertEqual(self.pts("https://1.2.3.4"), 20 + 5)        # ip +20, digit in domain +5 (3 dots is not more than 3)
        self.assertEqual(self.pts("https://a.com/x@y"), 15)
        self.assertEqual(self.pts("https://a.com/" + "p" * 70), 15 + 8)  # >75 chars +15, path>40 +8
        self.assertEqual(self.pts("https://a.b.c.d.com"), 10)
        self.assertEqual(self.pts("https://a-b.com"), 10)
        self.assertEqual(self.pts("https://a1.com"), 5)
        self.assertEqual(self.pts("https://bit.ly/x"), 25)
        self.assertEqual(self.pts("https://a.com/login"), 8)
        self.assertEqual(self.pts("https://a.com/a//b"), 10)
        self.assertEqual(self.pts("https://a.com/a%20b"), 8 + 10)        # % +8 and hex +10
        self.assertEqual(self.pts("https://a_b.com"), 8)
        self.assertEqual(self.pts("https://a.com/?a=1&b=2&c=3&d=4"), 10)
        self.assertEqual(self.pts("https://a.zip"), 15)
        self.assertEqual(self.pts("https://a.com/1/2/3/4/5/6"), 5)

    def test_email_rules(self):
        self.assertEqual(analyze_email("hello", sender="X <x@a-b.com>")["score"], 15)
        self.assertEqual(analyze_email("hello", sender="X <x@abc.click>")["score"], 15)
        self.assertEqual(analyze_email("hello", sender="PayPal <x@other.com>")["score"], 20)
        self.assertEqual(analyze_email("urgent")["score"], 10)
        self.assertEqual(analyze_email("see https://a.com")["score"], 10)
        self.assertEqual(analyze_email("see http://a.com")["score"], 20)
        self.assertEqual(analyze_email("see https://bit.ly/x")["score"], 10 + 15)
        self.assertEqual(analyze_email("open file.exe")["score"], 15)

    def test_sms_rules(self):
        self.assertEqual(analyze_sms("otp")["score"], 10)
        self.assertEqual(analyze_sms("see https://a.com")["score"], 15)
        self.assertEqual(analyze_sms("see https://bit.ly/x")["score"], 30)

    def test_levels(self):
        from analyzer.risk_engine import calculate_risk
        self.assertEqual([calculate_risk(s) for s in (39, 40, 59, 60, 79, 80)],
                         ["Low", "Medium", "Medium", "High", "High", "Critical"])


class Tips(unittest.TestCase):
    def test_tips_match_findings(self):
        r = analyze_sms("Your OTP is 1234, urgent")
        tips = personalized_tips("sms", r)
        self.assertTrue(any("OTP" in t for t in tips))
        self.assertTrue(any("urgency" in t for t in tips))
        self.assertFalse(any("attachment" in t for t in tips))
        self.assertEqual(len(tips), len(set(tips)))

    def test_fallback_when_nothing_found(self):
        tips = personalized_tips("sms", analyze_sms("See you at lunch"))
        self.assertEqual(len(tips), 2)

    def test_url_http_and_shortener(self):
        tips = personalized_tips("url", analyze_url("http://bit.ly/abc"))
        self.assertIn("Verify the original destination before opening the link.", tips)
        self.assertIn("Avoid entering sensitive information on unsecured websites.", tips)


class QR(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.c = app.test_client()

    def post(self, data, name="q.png"):
        return self.c.post("/qr", data={"qr_image": (io.BytesIO(data), name)}, content_type="multipart/form-data")

    def test_all_examples_decode_and_analyze(self):
        for x in QR_EXAMPLES:
            data = qr_bytes(x["id"])
            self.assertEqual(decode_qr(data), x["payload"], x["id"])
            r = self.post(data, f"qr_{x['id']}.png")
            self.assertEqual(r.status_code, 200, x["id"])
            html = r.get_data(as_text=True)
            self.assertIn("QR code analysis result", html)
            self.assertIn("was not opened" if x["payload"].startswith("http") else "plain text", html)

    def test_link_goes_to_url_analyzer(self):
        html = self.post(qr_bytes("fake-login")).get_data(as_text=True)
        self.assertIn("Critical risk", html)
        self.assertIn("Avoid entering personal information on suspicious websites.", html)
        self.assertIn('name="origin" value="qr"', html)

    def test_bad_uploads(self):
        self.assertEqual(self.post(b"not an image at all", "x.png").status_code, 400)
        self.assertEqual(self.post(b"GIF89a" + b"0" * 100, "x.png").status_code, 400)
        self.assertEqual(self.post(b"", "x.png").status_code, 400)
        self.assertEqual(self.c.post("/qr", data={}, content_type="multipart/form-data").status_code, 400)
        # a real PNG with no QR code in it
        import cv2
        import numpy as np
        ok, png = cv2.imencode(".png", np.full((200, 200, 3), 255, np.uint8))
        r = self.post(png.tobytes())
        self.assertEqual(r.status_code, 422)
        self.assertIn("No readable QR code", r.get_data(as_text=True))
        # absurd dimensions are refused before decoding
        import struct
        fake = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 60000, 60000) + b"\x08\x02\x00\x00\x00" + b"0" * 20
        self.assertEqual(self.post(fake).status_code, 400)

    def test_too_large(self):
        r = self.post(b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024))
        self.assertEqual(r.status_code, 413)
        self.assertIn("4 MB", r.get_data(as_text=True))




class Quiz(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.c = app.test_client()

    def test_bank(self):
        self.assertGreaterEqual(len(QUESTIONS), 40)
        self.assertEqual(len({q["question"] for q in QUESTIONS}), len(QUESTIONS))
        for lvl in ("easy", "medium", "hard"):
            self.assertGreaterEqual(sum(q["difficulty"] == lvl for q in QUESTIONS), 12)
        for q in QUESTIONS:
            self.assertEqual(len(q["options"]), 4)
            self.assertEqual(len(set(q["options"])), 4)
            self.assertTrue(q["explanation"])

    def test_api_difficulties_and_validation(self):
        for d in ("easy", "medium", "hard", "mixed"):
            data = self.c.get(f"/api/quiz/start?difficulty={d}").get_json()
            qs = data["questions"]
            self.assertEqual(len(qs), 10)
            self.assertEqual(len({q["id"] for q in qs}), 10)
            if d != "mixed":
                self.assertTrue(all(q["difficulty"] == d for q in qs))
            else:
                self.assertEqual({q["difficulty"] for q in qs}, {"easy", "medium", "hard"})
        self.assertEqual(self.c.get("/api/quiz/start?difficulty=extreme").status_code, 400)

    def test_correct_answer_survives_shuffling(self):
        bank = {q["id"]: q for q in QUESTIONS}
        moved = 0
        for _ in range(30):
            for q in build_quiz("mixed"):
                self.assertEqual(q["options"][q["answer"]], bank[q["id"]]["options"][0])
                moved += q["answer"] != 0
        self.assertGreater(moved, 100)          # answers do not sit in a fixed slot

    def test_fresh_sets_and_recency(self):
        seen, history, orders = [], [], set()
        for _ in range(4):                       # 4 x 10 of 15 hard questions
            quiz = build_quiz("hard", history)
            ids = [q["id"] for q in quiz]
            orders.add(tuple(ids))
            if len(seen) + 10 <= 15:
                self.assertFalse(set(ids) & set(seen))   # no recent repeats while unused ones remain
            seen = ids
            history = update_recent(history, quiz)
        self.assertGreater(len(orders), 1)
        # in one session via the API: second attempt avoids the first as far as possible
        a = {q["id"] for q in self.c.get("/api/quiz/start?difficulty=medium").get_json()["questions"]}
        b = {q["id"] for q in self.c.get("/api/quiz/start?difficulty=medium").get_json()["questions"]}
        self.assertEqual(len(a & b), 5)         # 15 questions, 10 per round: only the unavoidable overlap

    def test_browser_history_is_respected(self):
        first = self.c.get("/api/quiz/start?difficulty=hard").get_json()["questions"]
        ids = ",".join(str(q["id"]) for q in first)
        c2 = app.test_client()                      # a fresh session, only the browser history is sent
        second = c2.get(f"/api/quiz/start?difficulty=hard&recent={ids}").get_json()["questions"]
        self.assertEqual(len({q["id"] for q in first} & {q["id"] for q in second}), 5)
        junk = c2.get("/api/quiz/start?difficulty=hard&recent=abc,,-1,99999999").get_json()["questions"]
        self.assertEqual(len(junk), 10)

    def test_page(self):
        html = self.c.get("/quiz").get_data(as_text=True)
        for t in ["Easy", "Medium", "Hard", "Mixed", "Start Quiz", "Basic cybersecurity and phishing awareness questions.",
                  "A combination of Easy, Medium, and Hard questions."]:
            self.assertIn(t, html)


class ScammedAboutContact(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.c = app.test_client()

    def test_scammed(self):
        html = self.c.get("/scammed").get_data(as_text=True)
        for t in ["UPI Payment Scam", "Credit/Debit Card Scam", "Phishing Link Scam", "OTP Sharing Scam", "Fake Job/Recruitment Scam",
                  "Online Shopping Scam", "Social Media Account Hacking", "Investment Scam", "Fake Customer Support Scam",
                  "QR Code Scam", "Identity Theft", "Email/SMS Fraud", "https://cybercrime.gov.in/", "1930",
                  "Immediate steps", "Evidence to preserve", "Where and how to report", "Common warning signs",
                  "does not file complaints, recover money or block transactions"]:
            self.assertIn(t, html)
        self.assertEqual(html.count('class="card scam-detail"'), 12)
        self.assertIn("Private or your provider", html)
        self.assertNotIn("npci.org.in", html)
        self.assertIn("First raise a complaint inside the UPI app", html)

    def test_about(self):
        html = self.c.get("/about").get_data(as_text=True)
        self.assertIn("PhishGuard is an awareness and assistance tool. Its results are not a guarantee that a URL, message, or email is completely safe or malicious, and it is not an official security certification.", html)
        for t in ["URL Analysis", "Email Detection", "SMS Protection", "QR Code Scanning", "About PhishGuard",
                  "How It Works", "Risk Assessment", "Our Purpose", 'role="tablist"']:
            self.assertIn(t, html)
        self.assertNotIn("Dashboard", html)
        self.assertNotIn("Privacy", html)
        self.assertIn("does not use machine learning", html)
        self.assertNotRegex(html, r"\d+(\.\d+)?% accura")

    def test_contact(self):
        html = self.c.get("/contact").get_data(as_text=True)
        for t in ["Get in Touch", "Copy Email", "thephishguardai@gmail.com"]:
            self.assertIn(t, html)
        for gone in ["Full Name", "Send Message", "<form", "mailto:", "textarea"]:
            self.assertNotIn(gone, html)
        self.assertNotIn("Site owner", html)

    def test_contact_shows_configured_email(self):
        import config
        old = (config.CONTACT_EMAIL, config.CONTACT_EMAIL_IS_PLACEHOLDER)
        config.CONTACT_EMAIL, config.CONTACT_EMAIL_IS_PLACEHOLDER = "hello@phishguard.test", False
        try:
            html = self.c.get("/contact").get_data(as_text=True)
        finally:
            config.CONTACT_EMAIL, config.CONTACT_EMAIL_IS_PLACEHOLDER = old
        self.assertIn("hello@phishguard.test", html)
        self.assertNotIn("not a real address", html)
        self.assertNotIn("disabled", html)

    def test_contact_email_is_configurable(self):
        import config
        with open(os.path.join(ROOT, "config.py")) as fh:
            self.assertIn("CONTACT_EMAIL", fh.read())
        self.assertIn("@", config.CONTACT_EMAIL)


class Reports(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.c = app.test_client()

    def fetch(self, data):
        r = self.c.post("/download_report", data=data)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/pdf")
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertRegex(r.headers["Content-Disposition"], r"PhishGuard_\w+_Report_\d{8}_\d{6}\.pdf")
        self.assertTrue(r.data.startswith(b"%PDF-"))
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(r.data))
        return "\n".join(p.extract_text() for p in reader.pages), r

    def test_url_report(self):
        text, _ = self.fetch({"type": "url", "text": URL_HIGH})
        for t in ["PhishGuard", "Scan type", "URL", "Scan date and time", "Risk score", "Risk level", "Critical",
                  "Detection reasons", "Suspicious keywords", "Security tips for this scan", "paypal"]:
            self.assertIn(t, text)

    def test_email_report_with_special_characters(self):
        text, _ = self.fetch({"type": "email", "sender": "PayPal <x@paypa1-secure.com>", "subject": "Urgent <b>verify</b> & act",
                              "text": "Click here http://bit.ly/x password\nline \u20b9 \U0001F600 \u0928\u092e\u0938\u094d\u0924\u0947 </para> &amp;"})
        self.assertIn("Email", text)
        self.assertIn("<b>verify</b>", text)
        self.assertIn("What the findings mean", text)
        self.assertIn("Some characters could not be shown", text)

    def test_sms_report_and_long_text(self):
        text, _ = self.fetch({"type": "sms", "text": SMS_EXAMPLES[6]["text"]})
        self.assertIn("SMS", text)
        text, r = self.fetch({"type": "url", "text": "http://a.com/" + "a" * 1800})
        self.assertGreater(len(r.data), 1000)

    def test_very_long_unbroken_text_wraps_inside_page(self):
        import shutil, subprocess, tempfile
        if not shutil.which("pdftoppm"):
            self.skipTest("pdftoppm not installed")
        import cv2
        r = self.c.post("/download_report", data={"type": "sms", "text": "x" * 2500})
        self.assertEqual(r.status_code, 200)
        with tempfile.TemporaryDirectory() as d:
            pdf = os.path.join(d, "r.pdf")
            with open(pdf, "wb") as fh:
                fh.write(r.data)
            subprocess.run(["pdftoppm", "-r", "50", "-png", "-f", "1", "-l", "1", pdf, os.path.join(d, "p")], check=True)
            img = cv2.imread(next(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".png")), 0)
        cols = (img < 200).any(axis=0).nonzero()[0]
        page_w_mm = img.shape[1] / 50 * 25.4
        self.assertLess(cols.max() / 50 * 25.4, page_w_mm - 15)     # ink stays inside the right margin

    def test_qr_report(self):
        text, r = self.fetch({"type": "url", "origin": "qr", "text": URL_HIGH})
        self.assertIn("QR code", text)
        self.assertIn("QR_Report", r.headers["Content-Disposition"])

    def test_bad_requests_get_a_friendly_page(self):
        for data in [{}, {"type": "url", "text": ""}, {"type": "bogus", "text": "x"}]:
            r = self.c.post("/download_report", data=data)
            self.assertEqual(r.status_code, 400)
            self.assertIn("Run an analysis first", r.get_data(as_text=True))
        self.assertEqual(self.c.get("/download_report").status_code, 302)


if __name__ == "__main__":
    unittest.main()
