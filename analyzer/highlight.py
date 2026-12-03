import re
from markupsafe import Markup, escape


def highlight(text, keywords):
    """Return the text HTML-escaped, with every matched keyword wrapped in <mark>."""
    keywords = sorted({k for k in keywords if k}, key=len, reverse=True)
    if not keywords:
        return escape(text)

    pattern = re.compile("|".join(re.escape(k) for k in keywords), re.I)
    out, last = [], 0
    for m in pattern.finditer(text):
        out.append(escape(text[last:m.start()]))
        out.append(Markup('<mark>') + escape(m.group(0)) + Markup('</mark>'))
        last = m.end()
    out.append(escape(text[last:]))
    return Markup("").join(out)
