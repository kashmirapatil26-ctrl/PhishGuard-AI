# PhishGuard

A Flask web app that checks links, emails, text messages and QR codes for phishing warning signs using fixed, rule-based detection. It never opens a link. **No database is used.**

## Features
- **Analyzer** with four modes: URL, Email, SMS and QR Code. The button label changes with the mode (Analyze URL / Email / SMS / QR Code).
- **Try Example**: one button that loads a different example for the selected mode (safe, low, suspicious and high-risk samples). Examples use reserved or non-existent domains and are never auto-analyzed.
- **QR scanner**: PNG/JPG/JPEG, validated by file content and size. A link inside the QR code goes to the URL analyzer, other text goes to the SMS analyzer. Nothing is ever opened.
- **Results**: risk score, level, detection reasons, highlighted suspicious keywords with explanations (HTML-escaped), tips matched to the findings, PDF report.
- **Quiz**: Easy / Medium / Hard / Mixed, 45 questions, fresh shuffled set each round, answers and options shuffled, explanation after you confirm each answer.
- **Scammed?**: 12 scam types with warning signs, immediate steps, evidence to keep, and Indian official reporting resources (cybercrime.gov.in, 1930, Sanchar Saathi, RBI, SEBI, NPCI, National Consumer Helpline, UIDAI).
- **About**: expandable feature cards and four tabs (About PhishGuard, How It Works, Risk Assessment, Our Purpose). The Risk Assessment tab lists the real scoring rules.
- **Contact**: simple contact information with a Copy Email button. No form, no mailto, nothing is sent or stored.
- **Home**: a cinematic, simulated breach screen. Alert windows appear, dim into the background, then the tagline emerges over them. It replays on every visit to Home, can be skipped, and is shown instantly for reduced-motion users. The alerts are visual effects only; nothing on the visitor's device is scanned.
- The Dashboard was removed (page, route, scan statistics and charts).

## Run (Windows, VS Code terminal)
```
cd PhishGuard-AI-main
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000. In PowerShell, if activation is blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first (or use Command Prompt). Fonts (Orbitron, Inter, JetBrains Mono) load from Google Fonts, so the first load needs internet; without it the site falls back to system fonts.

## Set your contact email
Open `config.py` and change `CONTACT_EMAIL` (or set the `PHISHGUARD_CONTACT_EMAIL` environment variable). It ships with the placeholder `your-email@example.com`; while it is unchanged the Contact page says it is a placeholder and disables Copy Email.

## Tests
```
pip install pypdf
python -m unittest discover -s tests -v
```
The tests also check that every point value listed on the About page matches the analyzer code.

## Project layout
- `app.py` routes; `config.py` settings (contact email, limits)
- `analyzer/` url/email/sms checkers, `risk_engine`, `security_tips`, `explain`, `highlight`, `qr_scanner`, `report_generator`, `examples`, `quiz_questions`, `scam_guide`
- `templates/` one template per page, `static/` css, js, images
- `tools/generate_qr_examples.py` rebuilds the sample QR images
- `tests/` automated tests

## Notes
- Set `FLASK_DEBUG=1` only on your own machine when developing; the debugger must never be exposed publicly.
- Quiz history (recently shown question ids) is kept in your browser's localStorage, with a signed session cookie as a fallback.
- The Home background is `static/images/cyber-bg.jpg` (your Image 1). A higher-resolution version will look sharper on large screens.
