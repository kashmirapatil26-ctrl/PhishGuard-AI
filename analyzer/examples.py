"""Try Example data for the Analyzer page.

Every example is safe to look at. The suspicious-looking ones use reserved or
non-existent domains (.example, example.com, the 192.0.2.x documentation range),
so nothing here points at a real malicious site. Examples are only loaded into
the form; they are never analysed until the user presses Analyze.

`level` is only a label for these samples. The real result always comes from the
analyzers.
"""

URL_EXAMPLES = [
    {"level": "safe", "text": "https://www.wikipedia.org"},
    {"level": "safe", "text": "https://www.python.org/downloads/"},
    {"level": "low", "text": "http://example.com/account"},
    {"level": "low", "text": "https://my-reading-list.example.org/blog/2026"},
    {"level": "suspicious", "text": "http://example.com/verify-account"},
    {"level": "suspicious", "text": "https://login-secure-account.example.net/verify-password"},
    {"level": "high", "text": "http://secure-login.paypal-verify-account.example/signin?update=password&id=48213"},
    {"level": "high", "text": "http://192.0.2.45/login/verify-account.php"},
]

EMAIL_EXAMPLES = [
    {"level": "safe",
     "sender": "Priya Sharma <priya@company.example>",
     "subject": "Notes from Thursday's meeting",
     "body": ("Hi team,\n\nThanks for joining today. The notes are in the shared folder "
              "and the next catch-up is on Thursday at 11am.\n\nRegards,\nPriya")},
    {"level": "safe",
     "sender": "Library Desk <notices@library.example.org>",
     "subject": "Your reserved book is ready",
     "body": ("Hello,\n\nThe book you reserved is ready at the front desk and will be held "
              "until Friday. Please bring your library card.\n\nThank you,\nCity Library")},
    {"level": "low",
     "sender": "Orders <orders@shop.example.com>",
     "subject": "Your order has shipped",
     "body": ("Hi Sam,\n\nYour order is on its way. You can follow it any time at "
              "https://shop.example.com/orders\n\nThanks for shopping with us.")},
    {"level": "suspicious",
     "sender": "IT Helpdesk <helpdesk@company.example>",
     "subject": "Password expires soon",
     "body": ("Hello,\n\nYour password expires in 2 days. Please update your account at "
              "https://intranet-login.example.com to keep your mailbox active.\n\nIT Helpdesk")},
    {"level": "high",
     "sender": "PayPal Security <support@paypa1-secure.example>",
     "subject": "Urgent: your account suspended - verify now",
     "body": ("Dear customer,\n\nWe detected unusual activity and your account suspended. "
              "You must verify your password and confirm your bank details immediately "
              "or your account will be locked.\n\nClick here to restore access: "
              "http://tinyurl.example/restore\n\nThank you,\nSecurity Team")},
    {"level": "high",
     "sender": "Accounts Team <billing@amaz0n-help.example>",
     "subject": "Invoice attached - immediate action required",
     "body": ("Hello,\n\nYour payment failed. Open the attached invoice.zip and click here to "
              "update your account details: http://tinyurl.example/pay\n\nAct now to avoid a "
              "penalty.")},
]

SMS_EXAMPLES = [
    {"level": "safe", "text": "Hi! Your cab is arriving in 3 minutes. Have a great ride."},
    {"level": "safe", "text": "Reminder: your dentist appointment is tomorrow at 4:30 pm. Reply C to cancel."},
    {"level": "low", "text": "482913 is your OTP for logging in. Do not share it with anyone. - Example Bank"},
    {"level": "low", "text": "Your package will arrive today between 2 and 4 pm. Track it at https://courier.example.com/track/48213"},
    {"level": "suspicious", "text": "Urgent: your parcel is on hold. Click here immediately to reschedule delivery: http://parcel-redelivery.example.com"},
    {"level": "suspicious", "text": "You have a refund waiting. Confirm your details here: http://tinyurl.example/refund"},
    {"level": "high", "text": ("URGENT: Your bank account is blocked. Verify your KYC and share the OTP now "
                              "to avoid suspension: http://tinyurl.example/bank-kyc-update")},
    {"level": "high", "text": "Congratulations winner! Claim your prize now, free gift. Click here: http://tinyurl.example/claim-gift"},
]

# QR examples are PNG files in static/images/qr_examples/ (see tools/generate_qr_examples.py).
# The payload is the text the QR code contains.
QR_EXAMPLES = [
    {"id": "wikipedia", "level": "safe", "payload": "https://www.wikipedia.org"},
    {"id": "python", "level": "safe", "payload": "https://www.python.org"},
    {"id": "plain-text", "level": "safe", "payload": "Welcome to the PhishGuard test QR code. This one only contains plain text."},
    {"id": "menu", "level": "low", "payload": "http://example.com/menu"},
    {"id": "verify", "level": "suspicious", "payload": "http://example.com/verify-account"},
    {"id": "fake-login", "level": "high",
     "payload": "http://secure-login.paypal-verify-account.example/signin?update=password&id=48213"},
    {"id": "bank-text", "level": "high",
     "payload": "URGENT: Your bank account is blocked. Verify your KYC and share the OTP immediately."},
]


def examples_for_page(static_url):
    """Build the JSON the Analyzer page embeds. `static_url` maps a static path to a URL."""
    qr = [{"level": q["level"], "image": static_url(f"images/qr_examples/qr_{q['id']}.png"),
           "name": f"qr_{q['id']}.png"} for q in QR_EXAMPLES]
    return {"url": URL_EXAMPLES, "email": EMAIL_EXAMPLES, "sms": SMS_EXAMPLES, "qr": qr}
