"""Personalised security tips.

Tips are chosen from what the analyzers actually found: the `flags` each
analyzer returns, plus a few phrases in the detection `reasons` as a second
signal. Nothing is shown just to fill space. Only when no specific indicator
was found does a short general tip appear instead.
"""

# indicator -> tip. Order here is the order tips are shown in.
TIPS = {
    "suspicious_url": "Avoid entering personal information on suspicious websites.",
    "shortener": "Verify the original destination before opening the link.",
    "http": "Avoid entering sensitive information on unsecured websites.",
    "no_https": "A page without HTTPS sends what you type unencrypted. Do not log in or pay on it.",
    "ip": "Genuine services use domain names. A raw IP address in a link is a strong warning sign.",
    "at_symbol": "A browser ignores everything before an '@' in a link, so the real site is the part after it.",
    "tld": "Unusual endings such as .zip, .click or .gq are cheap and often abused. Treat them with suspicion.",
    "keywords": "Look-alike sites stuff in words like 'secure', 'login' or a brand name. Check the real domain at the end of the host name.",
    "sender": "Verify the sender before responding. Check the full address, not just the display name.",
    "urgency": "Be cautious of messages creating unnecessary urgency. Real banks and employers give you time.",
    "otp": "Never share your OTP with anyone. No bank, courier or app will ask you to read it out.",
    "password": "Never share your password through email or SMS.",
    "credentials": "Do not sign in through a link in a message. Open the official site or app yourself.",
    "attachment": "Do not open unexpected attachments, especially .exe, .zip and macro-enabled Office files.",
    "insecure_link": "A link that does not use HTTPS is a warning sign. Avoid entering sensitive information on it.",
    "link": "Hover over (or long-press) a link and compare its domain with the real company's site before opening it.",
    "money": "Unexpected prizes, refunds and money requests are common bait. If you did not enter a contest, you did not win it.",
    "prize": "Free gifts and rewards that need a click or a fee are a classic scam. Delete the message.",
    "bank": "If a bank alert worries you, open your banking app or call the number on your card instead of using anything in the message.",
}

# phrases in a detection reason -> indicator (second signal, in case a flag is missing)
REASON_HINTS = [
    ("website does not use https", "no_https"),
    ("insecure http", "http"),
    ("ip address", "ip"),
    ("'@' symbol", "at_symbol"),
    ("shortened", "shortener"),
    ("suspicious tld", "tld"),
    ("suspicious keyword detected", "keywords"),
    ("risky attachment", "attachment"),
    ("sender domain", "sender"),
    ("display name mentions", "sender"),
    ("a link does not use https", "insecure_link"),
]

LEVEL_TIPS = {
    "Low": "No strong warning signs were found, but a low score is not a guarantee. If something still feels off, check with the sender another way.",
    "Medium": "Verify before you trust it: contact the sender through a channel you already know.",
    "High": "Do not click, reply or download. Report the message and delete it.",
    "Critical": "Treat this as an attack. Do not interact with it, and if you already did, change your passwords and tell your bank or IT team.",
}

GENERAL = {
    "url": "Type well-known sites into the address bar yourself instead of following links.",
    "email": "Check the sender's full address, not just the display name, before you act on an email.",
    "sms": "Delete unexpected texts about parcels, banks or prizes without replying.",
    "qr": "Only scan QR codes from sources you trust, and read the link your phone shows before opening it.",
}
FALLBACK = "When unsure, contact the company using a phone number or website you already trust."


def _indicators(analysis_type, result):
    found = set(result.get("flags", []))
    for reason in result.get("reasons", []):
        low = reason.lower()
        for hint, key in REASON_HINTS:
            if hint in low:
                found.add(key)
    if analysis_type in ("url", "qr") and result.get("level") in ("Medium", "High", "Critical"):
        found.add("suspicious_url")
    # "http" is the more specific tip; don't show both unsecured-site tips
    if "http" in found:
        found.discard("no_https")
    return found


def personalized_tips(analysis_type, result, limit=6):
    """Return de-duplicated tips matched to this scan's findings (at most `limit`)."""
    found = _indicators(analysis_type, result)
    specific = [tip for key, tip in TIPS.items() if key in found]

    tips = []
    if result.get("reasons"):
        tips.append(LEVEL_TIPS.get(result.get("level"), LEVEL_TIPS["Low"]))
    tips += specific
    if not specific:
        tips.append(GENERAL.get(analysis_type, GENERAL["url"]))
        tips.append(FALLBACK)

    out = []
    for t in tips:
        if t not in out:
            out.append(t)
    return out[:limit]
