"""Plain-language reasons why a matched word or phrase is a phishing signal."""
import re

RULES = [
    (("urgent", "immediately", "act now", "expire", "expires", "limited", "limited offer",
      "locked", "blocked", "immediate action required"),
     "Creates pressure so you act before you think."),
    (("verify", "verification", "confirm", "update your", "kyc", "login", "signin",
      "verify account", "update your account"),
     "Pushes you to 'verify' or 'update' details, a common way to steal logins."),
    (("password", "pin", "otp"),
     "Asks for a secret that only you should know. Real organisations never ask for it by message."),
    (("account suspended", "suspended", "security alert"),
     "Threatens to lock you out to scare you into clicking."),
    (("bank", "bank details", "wire transfer", "social security", "refund"),
     "Targets financial details or claims to be your bank."),
    (("winner", "prize", "lottery", "gift", "claim", "reward", "free", "claim your prize"),
     "Offers something for nothing, the classic bait in prize scams."),
    (("click", "click here", "dear customer"),
     "Generic wording that pushes you to a link without naming you."),
    ((".exe", ".scr", ".zip", ".js", ".vbs", ".docm"),
     "Attachment types often used to deliver malware."),
]


def explain(keywords):
    """Return a de-duplicated list of {'word', 'why'} for the matched keywords."""
    out, seen = [], set()
    for kw in keywords:
        key = kw.lower()
        if key in seen:
            continue
        seen.add(key)
        why = None
        if re.match(r"(https?://|www\.)", key):
            why = "A link in the message. Check the real domain before opening it."
        else:
            for words, text in RULES:
                if key in words:
                    why = text
                    break
        if why is None:
            why = "Suspicious pattern found in the address or domain."
        out.append({"word": kw, "why": why})
    return out
