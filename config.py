"""Central place for the few settings someone may want to change.

CONTACT_EMAIL is the address shown on the Contact page (with a "Copy Email"
button). It is a placeholder on purpose: replace it with your real address
here, or set the PHISHGUARD_CONTACT_EMAIL environment variable. While it still
ends in @example.com the Contact page says the address is not set up yet and
disables the Copy button.
"""
import os

# >>> ENTER YOUR REAL CONTACT EMAIL ADDRESS HERE (replace your-email@example.com) <<<
CONTACT_EMAIL = os.environ.get("PHISHGUARD_CONTACT_EMAIL", "thephishguardai@gmail.com")
CONTACT_EMAIL_IS_PLACEHOLDER = CONTACT_EMAIL.endswith("@example.com")

# Input limits (characters). Keeps the app responsive and reports small.
MAX_URL_LENGTH = 2048
MAX_TEXT_LENGTH = 10000
MAX_FIELD_LENGTH = 300          # sender / subject

# QR upload limits
MAX_UPLOAD_BYTES = 4 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000   # rejects "decompression bomb" images before decoding

# Quiz
QUIZ_LENGTH = 10
