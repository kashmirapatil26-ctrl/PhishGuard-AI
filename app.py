import os
from datetime import datetime

from flask import (Flask, jsonify, redirect, render_template, request, send_file, session,
                   url_for)
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

import config
from analyzer.email_checker import analyze_email
from analyzer.examples import examples_for_page
from analyzer.explain import explain
from analyzer.highlight import highlight
from analyzer.qr_scanner import check_image, decode_qr, is_url
from analyzer.quiz_questions import DIFFICULTIES, build_quiz, update_recent
from analyzer.report_generator import generate_report, report_filename
from analyzer.scam_guide import CATEGORIES, COMMON_NEVER
from analyzer.security_tips import personalized_tips
from analyzer.sms_checker import analyze_sms
from analyzer.url_checker import analyze_url

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_UPLOAD_BYTES
# Only used to sign the small quiz-history cookie. Set PHISHGUARD_SECRET_KEY to keep it across restarts.
app.secret_key = os.environ.get("PHISHGUARD_SECRET_KEY") or os.urandom(24)

KINDS = ("url", "email", "sms", "qr")
TEXT_KINDS = ("url", "email", "sms")


# ------------------------------------------------------------------ helpers

def run_analysis(kind, text, sender="", subject=""):
    if kind == "url":
        return analyze_url(text)
    if kind == "email":
        return analyze_email(text, sender=sender, subject=subject)
    return analyze_sms(text)


def analyze_qr_payload(payload):
    """QR text that is a link goes to the URL analyzer; anything else is checked as message text."""
    if is_url(payload):
        return "url", analyze_url(payload)
    return "sms", analyze_sms(payload)


def build_result_context(kind, result, fields, report_payload, extra=None):
    """Shared context for result.html. `fields` is a list of (label, raw_text, highlight?)."""
    keywords = result.get("keywords", [])
    shown = [{"label": label, "html": highlight(raw, keywords if hl else [])}
             for label, raw, hl in fields if raw]
    ctx = {
        "result": result,
        "analysis_type": kind,
        "fields": shown,
        "explanations": explain(keywords) if kind in ("email", "sms", "qr") else [],
        "keywords": list(dict.fromkeys(k for k in keywords if k)),
        "tips": personalized_tips(kind, result),
        "report": report_payload,
        "has_highlights": bool(keywords),
    }
    if extra:
        ctx.update(extra)
    return ctx


def error_result(message):
    return {"score": 0, "level": "Low", "reasons": [message], "keywords": [], "flags": []}


def too_long(kind, text, sender="", subject=""):
    limit = config.MAX_URL_LENGTH if kind == "url" else config.MAX_TEXT_LENGTH
    if len(text) > limit:
        return f"That input is too long. The limit is {limit:,} characters."
    if len(sender) > config.MAX_FIELD_LENGTH or len(subject) > config.MAX_FIELD_LENGTH:
        return f"The sender and subject fields are limited to {config.MAX_FIELD_LENGTH} characters."
    return None


def render_analyzer(kind, error=None, status=200):
    page = render_template("analyzer.html", active="analyzer", kind=kind, error=error,
                           examples=examples_for_page(lambda p: url_for("static", filename=p)),
                           max_url=config.MAX_URL_LENGTH, max_text=config.MAX_TEXT_LENGTH)
    return page, status


def render_error(code, message):
    return render_template("error.html", active="", code=code, message=message), code


# ------------------------------------------------------------------ pages

@app.route("/")
def home():
    sample_url = "http://secure-login.paypal-verify-account.example/signin?update=password&id=48213"
    return render_template("index.html", active="home", sample_url=sample_url,
                           sample=analyze_url(sample_url))


@app.route("/analyzer")
def analyzer():
    kind = request.args.get("type", "url")
    if kind not in KINDS:
        kind = "url"
    return render_analyzer(kind)


@app.route("/quiz")
def quiz():
    return render_template("quiz.html", active="quiz", quiz_length=config.QUIZ_LENGTH)


@app.route("/scammed")
def scammed():
    return render_template("scammed.html", active="scammed", categories=CATEGORIES,
                           never=COMMON_NEVER)


@app.route("/about")
def about():
    return render_template("about.html", active="about")


@app.route("/contact")
def contact():
    return render_template("contact.html", active="contact", contact_email=config.CONTACT_EMAIL,
                           placeholder=config.CONTACT_EMAIL_IS_PLACEHOLDER)


# ------------------------------------------------------------------ quiz API

def parse_recent(raw):
    """Recent question ids sent by the browser (kept in localStorage), e.g. "3,17,22".
    Returns a list of ints, or None when nothing usable was sent."""
    if not raw:
        return None
    ids = []
    for part in raw.split(",")[:120]:
        part = part.strip()
        if part.isdigit() and len(part) <= 4:
            ids.append(int(part))
    return ids or None


@app.route("/api/quiz/start")
def quiz_start():
    """Build a fresh, shuffled question set. Recently used questions are avoided when possible."""
    difficulty = request.args.get("difficulty", "mixed").lower()
    if difficulty not in DIFFICULTIES:
        return jsonify({"error": "Unknown difficulty."}), 400
    recent = parse_recent(request.args.get("recent", ""))
    if recent is None:                     # no (valid) history from the browser: use the signed cookie
        recent = session.get("quiz_recent", [])
        if not isinstance(recent, list):
            recent = []
    questions = build_quiz(difficulty, recent, config.QUIZ_LENGTH)
    session["quiz_recent"] = update_recent(recent, questions)
    response = jsonify({"difficulty": difficulty, "questions": questions})
    response.headers["Cache-Control"] = "no-store"
    return response


# ------------------------------------------------------------------ analysis

@app.route("/analyze", methods=["POST"])
def analyze():
    kind = request.form.get("type", "")
    text = request.form.get("text", "").strip()
    sender = request.form.get("sender", "").strip()
    subject = request.form.get("subject", "").strip()

    if kind == "qr":                      # the shared form posts here only without JavaScript
        return redirect(url_for("analyzer", type="qr"))
    if kind not in TEXT_KINDS:
        return render_analyzer("url", error="Choose what you want to analyze first.", status=400)
    if not text:
        message = {"url": "Enter a web address to analyze.",
                   "email": "Paste the email message to analyze.",
                   "sms": "Paste the text message to analyze."}[kind]
        return render_analyzer(kind, error=message, status=400)
    problem = too_long(kind, text, sender, subject)
    if problem:
        return render_analyzer(kind, error=problem, status=400)

    try:
        result = run_analysis(kind, text, sender, subject)
    except Exception:                      # an analyzer bug should never show a stack trace
        app.logger.exception("analyzer failed")
        return render_analyzer(kind, error="Something went wrong while analyzing that. Please try again.", status=500)

    fields = []
    if kind == "email":
        fields += [("From", sender, True), ("Subject", subject, True)]
    fields.append(("URL" if kind == "url" else "Message", text, True))
    report = {"type": kind, "text": text, "sender": sender, "subject": subject, "origin": ""}
    return render_template("result.html", active="analyzer",
                           **build_result_context(kind, result, fields, report))


@app.route("/qr", methods=["GET", "POST"])
def qr():
    if request.method == "GET":            # the QR scanner now lives inside the Analyzer page
        return redirect(url_for("analyzer", type="qr"))

    upload = request.files.get("qr_image")
    if upload is None or not upload.filename:
        return render_analyzer("qr", error="Choose a PNG, JPG or JPEG image first.", status=400)
    data = upload.read(config.MAX_UPLOAD_BYTES + 1)
    problem = check_image(data, config.MAX_UPLOAD_BYTES, config.MAX_IMAGE_PIXELS)
    if problem:
        return render_analyzer("qr", error=problem, status=400)

    # Only decode pixels. The decoded content is NEVER opened or fetched by the server.
    payload = decode_qr(data)
    if payload is None or not payload.strip():
        return render_analyzer("qr", status=422, error=(
            "No readable QR code was found. Try a sharper, well-lit image with the whole code visible."))
    payload = payload.strip()
    if len(payload) > config.MAX_TEXT_LENGTH:
        return render_analyzer("qr", error="The QR code contains too much text to analyze.", status=400)

    inner_kind, result = analyze_qr_payload(payload)
    if inner_kind == "url":
        note = "This QR code contains a link. It was analyzed as text only and was not opened."
    else:
        note = "This QR code contains plain text, not a link. It was checked for scam wording."
    if payload.lower().startswith("upi://"):
        note += " It is a payment request: only scan UPI codes to pay, never to receive money."

    fields = [("QR content", payload, True)]
    report = {"type": inner_kind, "text": payload, "sender": "", "subject": "", "origin": "qr"}
    return render_template("result.html", active="analyzer",
                           **build_result_context("qr", result, fields, report, extra={"note": note}))


# ------------------------------------------------------------------ report

@app.route("/download_report", methods=["GET", "POST"])
def download_report():
    if request.method == "GET":
        return redirect(url_for("analyzer"))

    kind = request.form.get("type", "")
    origin = request.form.get("origin", "")
    text = request.form.get("text", "").strip()
    sender = request.form.get("sender", "").strip()
    subject = request.form.get("subject", "").strip()
    if kind not in TEXT_KINDS or not text:
        return render_error(400, "There is no scan to put in a report. Run an analysis first, then download its report.")
    if too_long(kind, text, sender, subject):
        return render_error(400, "That content is too long for a report.")

    try:
        result = run_analysis(kind, text, sender, subject)
        shown_kind = "qr" if origin == "qr" else kind
        submitted = f"From: {sender}\nSubject: {subject}\n\n{text}" if kind == "email" else text
        note = ""
        if shown_kind == "qr":
            note = ("Content read from a QR code image. It was analyzed as text and was not opened.")
        now = datetime.now()
        pdf = generate_report(result, shown_kind, submitted, personalized_tips(shown_kind, result, limit=6),
                              scanned_at=now, note=note,
                              explanations=(explain(result.get("keywords", []))
                                            if shown_kind in ("email", "sms", "qr") else []))
    except Exception:
        app.logger.exception("report generation failed")
        return render_error(500, "The report could not be created. Please run the scan again and retry.")

    response = send_file(pdf, mimetype="application/pdf", as_attachment=True,
                         download_name=report_filename(shown_kind, now), max_age=0)
    response.headers["Cache-Control"] = "no-store"
    return response


# ------------------------------------------------------------------ security headers and errors

@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Content-Security-Policy", (
        "default-src 'self'; img-src 'self' data: blob:; "
        "style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
        "script-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"))
    return response


@app.errorhandler(RequestEntityTooLarge)
def too_large(error):
    if request.path == "/qr":
        return render_analyzer("qr", error="That file is larger than 4 MB. Upload a smaller image.", status=413)
    return render_error(413, "That upload is too large.")


@app.errorhandler(HTTPException)
def http_error(error):
    messages = {404: "That page does not exist.", 405: "That action is not available on this page.",
                400: "That request could not be understood."}
    return render_error(error.code or 500, messages.get(error.code, "Something went wrong. Please try again."))


@app.errorhandler(Exception)
def unexpected_error(error):
    app.logger.exception("unexpected error")
    return render_error(500, "Something went wrong while handling that. Please try again.")


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="127.0.0.1", port=5000)
