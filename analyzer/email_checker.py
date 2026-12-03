from analyzer.risk_engine import calculate_risk
from analyzer.common import find_phrases, find_links, has_shortener

SUSPICIOUS_PHRASES = [
    "urgent", "verify", "verification", "password", "click", "bank", "winner",
    "gift", "lottery", "limited", "confirm", "account suspended", "suspended",
    "immediately", "expire", "expires", "locked", "security alert",
    "dear customer", "update your", "login", "social security",
    "wire transfer", "act now",
    # multi-word phrases (counted once, not again as their single-word parts)
    "verify account", "update your account", "click here", "bank details",
    "claim your prize", "immediate action required", "otp",
]

RISKY_ATTACHMENTS = [".exe", ".scr", ".zip", ".js", ".vbs", ".docm"]

# phrases that point at a specific kind of scam, used for personalised tips
CREDENTIAL_WORDS = {"password", "login", "verify", "verification", "confirm", "update your",
                    "verify account", "update your account"}
URGENCY_WORDS = {"urgent", "immediately", "expire", "expires", "act now", "limited", "locked",
                 "suspended", "account suspended", "immediate action required"}
MONEY_WORDS = {"bank", "wire transfer", "lottery", "winner", "gift", "social security",
               "bank details", "claim your prize"}


BRANDS = ["paypal", "amazon", "microsoft", "apple", "google", "netflix", "bank", "hdfc", "sbi", "icici"]
BAD_TLDS = (".zip", ".click", ".gq", ".work", ".review", ".country", ".xyz", ".top")


def check_sender(sender):
    """Return (points, reasons, flags, keywords) for the From address."""
    sender = (sender or "").strip()
    if not sender:
        return 0, [], set(), []
    low = sender.lower()
    domain = low.rsplit("@", 1)[-1].strip(" <>") if "@" in low else ""
    display = low.split("<")[0] if "<" in low else ""
    points, reasons, flags, kw = 0, [], set(), []

    if domain:
        if "-" in domain or any(c.isdigit() for c in domain):
            points += 15
            reasons.append(f"Sender domain looks unusual (hyphens or digits): {domain}")
            flags.add("sender"); kw.append(domain)
        if domain.endswith(BAD_TLDS):
            points += 15
            reasons.append(f"Sender domain uses a risky ending: {domain}")
            flags.add("sender"); kw.append(domain)
        for brand in BRANDS:
            if brand in display and brand not in domain:
                points += 20
                reasons.append(f"Display name mentions '{brand}' but the address is from {domain}.")
                flags.add("sender"); kw.append(domain)
                break
    return points, reasons, flags, kw


def analyze_email(text, sender="", subject=""):
    score = 0
    reasons = []
    flags = set()

    pts, sr, sf, skw = check_sender(sender)
    score += pts
    reasons += sr
    flags |= sf

    text = (subject + "\n" + text) if subject else text

    found = find_phrases(text, SUSPICIOUS_PHRASES)
    for word in found:
        score += 10
        reasons.append(f"Suspicious phrase detected: {word}")

    low = {w.lower() for w in found}
    if low & CREDENTIAL_WORDS:
        flags.add("credentials")
    if low & URGENCY_WORDS:
        flags.add("urgency")
    if low & MONEY_WORDS:
        flags.add("money")
    if "password" in low:
        flags.add("password")
    if "otp" in low:
        flags.add("otp")

    links = find_links(text)
    keywords = list(found) + skw

    if links:
        score += 10
        reasons.append(f"Email contains {len(links)} link(s) - check where they really lead.")
        flags.add("link")
        keywords += links
        if any(not l.lower().startswith("https://") for l in links):
            score += 10
            reasons.append("A link does not use HTTPS.")
    if has_shortener(text):
        score += 15
        reasons.append("Shortened link hides the real destination.")
        flags.add("shortener")

    lowered = text.lower()
    for ext in RISKY_ATTACHMENTS:
        if ext in lowered:
            score += 15
            reasons.append(f"Mentions a risky attachment type: {ext}")
            flags.add("attachment")
            keywords.append(ext)
            break

    score = min(score, 100)
    return {
        "score": score,
        "level": calculate_risk(score),
        "reasons": reasons,
        "keywords": keywords,
        "flags": sorted(flags),
    }
