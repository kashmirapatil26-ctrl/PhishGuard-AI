import re

LINK_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+", re.I)

SHORTENERS = ["bit.ly", "tinyurl", "goo.gl", "ow.ly", "is.gd", "buff.ly", "t.co", "rebrand.ly"]


def phrase_pattern(phrase):
    """Whole-word, case-insensitive pattern for a phrase."""
    return re.compile(r"\b" + re.escape(phrase) + r"\b", re.I)


def find_phrases(text, phrases):
    """Return the phrases (from the given list) that appear in the text.

    A short phrase is ignored when every place it appears sits inside a longer
    matched phrase. Example: "verify account" is counted once, not also as
    "verify". A short phrase that appears on its own elsewhere still counts.
    """
    matches = []  # (phrase, start, end)
    for p in phrases:
        for m in phrase_pattern(p).finditer(text):
            matches.append((p, m.start(), m.end()))

    def covered(s, e):
        return any(s2 <= s and e <= e2 and (e2 - s2) > (e - s) for _, s2, e2 in matches)

    kept = {p for p, s, e in matches if not covered(s, e)}
    return [p for p in phrases if p in kept]


def find_links(text):
    return [m.rstrip(".,);") for m in LINK_RE.findall(text)]


def has_shortener(text):
    low = text.lower()
    return any(s in low for s in SHORTENERS)
