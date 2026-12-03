from analyzer.risk_engine import calculate_risk
from analyzer.common import find_phrases, find_links, has_shortener

KEYWORDS = [
    "otp", "prize", "winner", "click", "verify", "urgent", "limited offer",
    "claim", "gift", "bank", "kyc", "blocked", "suspended", "expire",
    "expires", "free", "reward", "refund", "immediately", "pin",
    # multi-word phrases (counted once, not again as their single-word parts)
    "verify account", "account suspended", "click here", "password", "bank details",
    "claim your prize", "update your account", "immediate action required",
]

OTP_WORDS = {"otp", "pin", "kyc", "verify", "verify account"}
PRIZE_WORDS = {"prize", "winner", "gift", "claim", "reward", "free", "refund", "limited offer",
               "claim your prize"}
BANK_WORDS = {"bank", "blocked", "suspended", "account suspended", "bank details"}
URGENCY_WORDS = {"urgent", "immediately", "expire", "expires", "blocked", "suspended",
                 "account suspended", "immediate action required"}


def analyze_sms(text):
    score = 0
    reasons = []
    flags = set()

    found = find_phrases(text, KEYWORDS)
    for word in found:
        score += 10
        reasons.append(f"Suspicious keyword: {word}")

    low = {w.lower() for w in found}
    if low & OTP_WORDS:
        flags.add("otp")
    if low & PRIZE_WORDS:
        flags.add("prize")
    if low & BANK_WORDS:
        flags.add("bank")
    if low & URGENCY_WORDS:
        flags.add("urgency")
    if low & {"password", "update your account", "verify account"}:
        flags.add("password" if "password" in low else "credentials")

    keywords = list(found)
    links = find_links(text)
    if links:
        score += 15
        reasons.append("Message contains a link - banks and delivery firms rarely text links.")
        flags.add("link")
        keywords += links
    if has_shortener(text):
        score += 15
        reasons.append("Shortened link hides the real destination.")
        flags.add("shortener")

    score = min(score, 100)
    return {
        "score": score,
        "level": calculate_risk(score),
        "reasons": reasons,
        "keywords": keywords,
        "flags": sorted(flags),
    }
