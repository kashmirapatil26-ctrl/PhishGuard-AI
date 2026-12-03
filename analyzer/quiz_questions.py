"""Phishing awareness quiz: question bank and selection logic.

Each question is written once with its correct answer FIRST in `options`. The
quiz shuffles the options every time a quiz is built, and recomputes where the
correct answer ended up, so the stored order never leaks into the quiz.
"""
import random

EASY, MEDIUM, HARD, MIXED = "easy", "medium", "hard", "mixed"
DIFFICULTIES = (EASY, MEDIUM, HARD, MIXED)


def _q(qid, difficulty, topic, question, correct, wrong, why):
    return {"id": qid, "difficulty": difficulty, "topic": topic, "question": question,
            "options": [correct] + list(wrong), "explanation": why}


QUESTIONS = [
    # ------------------------------------------------------------------ EASY
    _q(1, EASY, "Phishing basics", "What is phishing?",
       "A fraud attempt that uses fake messages or websites to trick you into giving away information or money",
       ["A computer virus that slows down your phone", "A way of catching fish with a net online",
        "A free tool that scans your email for spelling errors"],
       "Phishing tricks people rather than breaking into machines. The message or site pretends to be someone you trust."),
    _q(2, EASY, "OTP safety", "Who should ever see the OTP sent to your phone for a payment or login?",
       "Only you, and only on the official app or site you are using",
       ["Your bank's customer care executive", "The delivery person who is at your door", "A friend helping you with the payment"],
       "An OTP proves it is you. A genuine bank, courier or app never asks you to read it out or forward it."),
    _q(3, EASY, "Password security", "Which habit best protects your accounts?",
       "Using a different long password for each important account",
       ["Using your birthday so you never forget it", "Using one strong password everywhere", "Writing your password in a message to yourself"],
       "If one site leaks a reused password, attackers try it on your other accounts. Unique passwords limit the damage."),
    _q(4, EASY, "Suspicious URLs", "A web address starts with https://. What does the 's' tell you?",
       "The connection is encrypted, but the site itself can still be fake",
       ["The site is certified as safe by the government", "The site has no viruses", "The site belongs to a bank"],
       "HTTPS protects data in transit. Phishing sites can use it too, so always check the domain name as well."),
    _q(5, EASY, "SMS scams", "You get a text saying you won a lottery you never entered. What should you do?",
       "Ignore and delete it, because a prize you did not enter is almost always a scam",
       ["Reply with your name to claim it", "Call the number in the message right away", "Forward it to all your contacts"],
       "Lottery and prize texts are bait. Replying or calling confirms your number is active and invites more attempts."),
    _q(6, EASY, "Suspicious URLs", "On a computer, how can you see where a link really goes before clicking?",
       "Hover the mouse over it and read the address shown at the bottom of the browser",
       ["Check how colourful the link text is", "Click it and see what happens", "Count the words in the link text"],
       "The text of a link can say anything. The real destination appears when you hover over it (or long-press on a phone)."),
    _q(7, EASY, "Email fraud", "Which of these is a typical sign of a phishing email?",
       "A threat to close your account today and a greeting like 'Dear customer'",
       ["It is addressed to you by your full name", "It arrives during working hours", "It has no links in it at all"],
       "Pressure and generic greetings are classic signs. Real companies rarely threaten you with deadlines by email."),
    _q(8, EASY, "UPI fraud", "When do you need to enter your UPI PIN?",
       "Only to send money or approve a payment you started yourself, never to receive money",
       ["To receive money from someone", "To claim a 'cashback' offer sent by message", "Whenever a seller asks for it"],
       "Receiving money never needs your PIN. If someone asks you to enter it to 'receive' money, they are taking money from you."),
    _q(9, EASY, "General online security", "What does two-factor authentication add to your login?",
       "A second proof of identity, such as a code or an approval on your phone, besides the password",
       ["A longer password that is generated for you", "Automatic deletion of suspicious emails", "A faster way to log in"],
       "Even if a scammer steals your password, they still need the second factor to get in."),
    _q(10, EASY, "General online security", "Is it a good idea to do online banking on free public Wi-Fi?",
       "No, use your mobile data or a network you trust instead",
       ["Yes, banks make every connection safe", "Yes, as long as the Wi-Fi has a password", "Yes, if you are quick"],
       "Open networks can be watched or faked. Avoid sensitive logins on them."),
    _q(11, EASY, "Social engineering", "A caller says they are from your bank and asks for your card's CVV. What should you do?",
       "Hang up and call the bank's official number printed on your card",
       ["Give it, because they already know your name", "Give only the first digit", "Ask them to send a WhatsApp message first"],
       "Banks never ask for a CVV, PIN or OTP over a call. Calling back on a number you trust ends the scam."),
    _q(12, EASY, "Malicious attachments", "Which unexpected email attachment is the riskiest to open?",
       "A file ending in .exe", ["A plain .txt file", "A small .jpg picture", "A .pdf you asked for"],
       "An .exe file is a program that can install malware the moment it runs."),
    _q(13, EASY, "General online security", "Where should you download apps from?",
       "The official app store or the company's own official website",
       ["Any link sent to you on WhatsApp", "A forum post that promises a free premium version", "A pop-up that says your phone needs an update"],
       "Apps from unofficial links can hide malware or spy on your messages and OTPs."),
    _q(14, EASY, "Email fraud", "You receive a suspicious email you do not plan to answer. What is the safest approach?",
       "Do not click or reply; report it as phishing and delete it",
       ["Reply 'unsubscribe' to stop it", "Click the link just to look", "Forward it to a colleague without a warning"],
       "Interacting with a scam message can mark you as an active target. Reporting helps your email provider block it."),
    _q(15, EASY, "General online security", "Why should you install software updates?",
       "They fix security holes that attackers use",
       ["They make your screen brighter", "They delete your old files", "They are only about new colours and icons"],
       "Many attacks use known flaws that updates already fix, so staying updated closes the door."),

    # ---------------------------------------------------------------- MEDIUM
    _q(16, MEDIUM, "Suspicious URLs", "Which address is most likely the real Netflix sign-in page?",
       "https://www.netflix.com/login",
       ["https://netflix.com.account-check.example/login", "https://netflix-support.example/login", "http://login.netflix.verify-now.example"],
       "Read the domain from right to left until the first '/'. Only the first address ends in netflix.com."),
    _q(17, MEDIUM, "SMS scams", "An unknown number texts a shortened link and says your parcel is held. What is the best step?",
       "Do not open it; check the delivery status in the courier's official app or website",
       ["Open it on a phone, since phones are safer", "Open it only if the link is short", "Reply STOP to the sender"],
       "Short links hide the real destination, and delivery texts from strangers are a common bait."),
    _q(18, MEDIUM, "Email fraud", "An email shows the name 'HDFC Bank' but the address is alerts@hdfc-secure-update.example. What does this suggest?",
       "The display name can be faked and the domain does not belong to the bank, so it is likely phishing",
       ["It is genuine because the name matches", "It is genuine because it contains 'hdfc'", "It is harmless advertising"],
       "Anyone can set a display name. The address after the @ shows who really sent it."),
    _q(19, MEDIUM, "SMS scams", "A text says your KYC expires today and asks you to click a link to update your PAN. What is the most likely explanation?",
       "A phishing attempt; banks do not ask you to update KYC through links in texts",
       ["A routine reminder you must follow quickly", "A message from the tax office", "A system error that fixes itself"],
       "Contact your bank through its app or branch. Do not share PAN, Aadhaar or card details through a link."),
    _q(20, MEDIUM, "QR scams", "A buyer on a marketplace sends you a QR code and says to scan it and enter your PIN to receive payment. What is happening?",
       "A scam: scanning and entering a PIN sends money out of your account",
       ["The normal way to receive money", "A safe test payment of a few rupees", "A bank verification step"],
       "You never scan a code or enter a PIN to receive money. Money arrives without any action from you."),
    _q(21, MEDIUM, "Fake job offers", "A recruiter offers you a job and asks for a registration fee before the interview. What should you think?",
       "Genuine employers do not charge candidates, so this is likely a job scam",
       ["The fee proves the company is serious", "It is normal if the fee is small", "It is fine if the offer letter looks professional"],
       "Fake offer letters are easy to make. Never pay to get a job, and check the company on its official website."),
    _q(22, MEDIUM, "Online shopping scams", "An unknown site sells a new phone at 70% off and accepts only UPI to a personal account. What is the best response?",
       "Walk away; extreme discounts with payment to an individual are warning signs of a fake store",
       ["Buy quickly before the stock ends", "Buy one to test if it is real", "Pay half now and half later"],
       "Fake shops vanish after payment. Prefer sites you know, and pay through methods that offer buyer protection."),
    _q(23, MEDIUM, "Malicious attachments", "You receive a file named invoice.pdf.exe. What is it really?",
       "A program disguised as a PDF using a double extension",
       ["A PDF that is also executable-safe", "A compressed PDF", "A harmless file with a long name"],
       "The last extension decides what the file is. Hidden extensions on some systems make this trick work."),
    _q(24, MEDIUM, "Password security", "Why is reusing the same password on several sites dangerous?",
       "A breach at one site gives attackers a working password for your other accounts",
       ["Websites block reused passwords", "It makes passwords expire faster", "It only matters for shopping sites"],
       "Attackers automatically try leaked passwords on many sites. This is called credential stuffing."),
    _q(25, MEDIUM, "Social engineering", "A message from an unknown number says 'I am your CEO, buy gift cards urgently and send me the codes'. What should you do?",
       "Verify through a number or channel you already know, and do not buy anything",
       ["Buy the cards to save time", "Reply asking for the amount first", "Send the codes in smaller batches"],
       "Impersonating a boss and creating urgency is a standard tactic. Gift card codes are impossible to get back."),
    _q(26, MEDIUM, "SMS scams", "A courier text asks for a small redelivery fee of a few rupees through a link. Why is this risky?",
       "The tiny fee is bait to collect your card or UPI details",
       ["The fee is too small to be real", "Couriers are not allowed to charge anything", "It means the parcel is lost"],
       "Scammers pick small amounts so people stop questioning. The real goal is your payment details."),
    _q(27, MEDIUM, "Social engineering", "A caller says you are due a refund and asks you to install a remote-control app so they can 'process' it. What is the danger?",
       "They can see and control your screen, including banking apps",
       ["The app will slow your phone slightly", "The refund will be delayed", "Nothing, because you control the app"],
       "Remote-access apps give a scammer full view of your screen and OTPs. Never install one at a stranger's request."),
    _q(28, MEDIUM, "Suspicious URLs", "Your browser shows a full-page warning 'Deceptive site ahead'. What is the wise choice?",
       "Go back to safety and do not continue to the site",
       ["Click Advanced and continue anyway", "Reload the page until it opens", "Turn off the browser's warnings"],
       "Browsers warn when a site matches known phishing or malware. Ignoring the warning is how people get caught."),
    _q(29, MEDIUM, "Email fraud", "In an email, the link text reads www.yourbank.com, but hovering shows a different address. What does this mean?",
       "The link goes somewhere else, so do not click it",
       ["The email program made a display error", "The link is faster than the real one", "It is a safe tracking link"],
       "A mismatch between displayed text and the real destination is a classic phishing trick."),
    _q(30, MEDIUM, "Password security", "You get a 'new sign-in' alert you did not trigger, with a button saying 'Secure your account'. What is best?",
       "Open the official site or app yourself and change your password there",
       ["Click the button, since it is a security alert", "Ignore it, because alerts are never real", "Reply to the email with your current password"],
       "The alert may be real, but the button may not be. Go to the account directly instead of using the email's link."),

    # ------------------------------------------------------------------ HARD
    _q(31, HARD, "Email fraud", "An email appears to be from your manager, uses her correct name, and asks you to buy vouchers discreetly. It comes from a free webmail address. What is this?",
       "Targeted impersonation (spear phishing); confirm with your manager by phone or in person",
       ["A normal request because the name is correct", "Random spam sent to everyone", "A problem with the company mail server"],
       "Attackers research names and roles to look believable. A work request from a personal address and secrecy are both red flags."),
    _q(32, HARD, "Email fraud", "A supplier emails new bank account details for a pending invoice. The sender domain differs from the usual one by a single letter. What is the safest action?",
       "Phone the supplier on a number you already have and confirm before paying anything",
       ["Reply to the email to confirm the details", "Pay a small test amount first", "Pay it, since the invoice number is correct"],
       "Changing payment details is a favourite fraud. Confirm through a separate, trusted channel."),
    _q(33, HARD, "QR scams", "An email says your electricity will be cut tonight unless you scan a QR code to pay a pending bill. What is the best approach?",
       "Check your bill in the provider's official app or website, not through the email",
       ["Scan it quickly to avoid disconnection", "Scan it, but only pay half", "Forward it so others can pay too"],
       "Disconnection threats plus a QR code are a known scam pattern. Official dues appear in your real account."),
    _q(34, HARD, "Social engineering", "On a video call, a person in uniform says you are under 'digital arrest' and must transfer money to be cleared. What should you do?",
       "End the call; no agency arrests people over video or demands money. Report it on 1930 or cybercrime.gov.in",
       ["Stay on the call so you are not accused of running", "Transfer money to prove your innocence", "Share your Aadhaar to confirm your identity"],
       "This is a pressure scam. Real law enforcement does not arrest by video call or ask for payments to 'verify' you."),
    _q(35, HARD, "Password security", "You receive repeated login approval prompts on your phone at night that you did not start. What should you do?",
       "Deny every request, then change your password and review your account's sign-in activity",
       ["Approve one so the prompts stop", "Ignore them, since you did not request them", "Turn off two-factor authentication"],
       "Attackers who know your password spam prompts hoping you approve one. Deny them and secure the account."),
    _q(36, HARD, "Phishing basics", "A newly installed app asks for permission to read and send all your email. What is the careful decision?",
       "Decline unless you fully trust the app, since broad permissions give it deep access",
       ["Accept, because the permission screen is from your email provider", "Accept, because apps need permissions to work", "Accept, then remove it tomorrow"],
       "Fake apps use real sign-in screens to gain permissions that act like a stolen password. Check what you are granting."),
    _q(37, HARD, "Suspicious URLs", "A link looks like 'paypal.com' but uses a letter from another alphabet that looks the same. What is this called?",
       "A homograph (look-alike character) attack; type the address yourself or use a bookmark",
       ["A normal international domain", "A broken link", "A slow server"],
       "Some characters from other alphabets look identical to Latin letters. Typing the address yourself avoids this."),
    _q(38, HARD, "Social engineering", "Your phone suddenly loses network for hours and you receive emails about a SIM change you did not request. What may be happening?",
       "A SIM-swap attack; contact your mobile operator and your bank right away",
       ["A temporary tower fault, so just wait", "A software update in progress", "A problem only with your charger"],
       "Attackers who take over your number receive your OTPs. Acting quickly limits the damage."),
    _q(39, HARD, "Social engineering", "A Telegram group promises 3% returns every day and members post screenshots of withdrawals. What should you conclude?",
       "It is very likely an investment scam; the returns are unrealistic and screenshots are easy to fake",
       ["It is safe because many people are posting", "It is safe if you start with a small amount", "It is legitimate because it uses a payment app"],
       "Early small payouts build trust before large losses. Check any adviser or platform on the regulator's official site."),
    _q(40, HARD, "Social engineering", "You search for a food-delivery refund number and call the first result. The agent asks you to scan a QR code to receive the refund. What is wrong?",
       "The number may be a fake listing, and scanning a QR code to 'receive' money takes money out",
       ["Nothing; search results are always verified", "Refunds are normally received by scanning codes", "The agent is allowed to ask for a QR scan"],
       "Scammers pay to appear in search results. Use the support option inside the official app."),
    _q(41, HARD, "General online security", "You entered your card details on a phishing page. What is the best immediate step?",
       "Call your bank to block the card at once, then report the incident on 1930 or cybercrime.gov.in",
       ["Wait to see if any charges appear", "Change your email wallpaper and restart the phone", "Delete the browser history"],
       "Speed matters most. Blocking the card stops further use; reporting helps trace and freeze the money."),
    _q(42, HARD, "General online security", "A loan app asks for access to your contacts and photos, and later threatens to message your contacts if you do not pay. What is the best approach?",
       "Stop using the app, do not pay under threat, keep the evidence and report it to cybercrime.gov.in",
       ["Pay quickly to protect your reputation", "Give it more permissions to settle the loan", "Ignore it and keep the app installed"],
       "Predatory loan apps use harassment. Reporting and removing the app's access is safer than paying under pressure."),
    _q(43, HARD, "Email fraud", "A colleague shares a document with you, but the email wording is unusual and the link opens a sign-in page. What is the careful move?",
       "Do not sign in; confirm with the colleague through another channel because their account may be compromised",
       ["Sign in, since it came from a known person", "Sign in on your phone instead", "Reply to the email asking if it is real"],
       "Compromised accounts are used to phish others. A known sender name does not prove the message is safe."),
    _q(44, HARD, "Social engineering", "A stranger texts a 'wrong number', becomes friendly over weeks and then suggests an investment app. What is likely going on?",
       "A long-con romance or friendship scam that builds trust before asking for money",
       ["A genuine friendship that happens to involve finance", "A harmless marketing campaign", "An error by the phone company"],
       "Scammers invest time in trust. Be cautious with investment advice from someone you have never met."),
    _q(45, HARD, "Social engineering", "A caller already knows your name and the last four digits of your card, so they say they must be from your bank. What is the correct view?",
       "That information can come from leaks, so it proves nothing; hang up and call the number on your card",
       ["It proves they are genuine", "It is safe to share the rest of the card number", "It is fine if they sound professional"],
       "Scammers collect personal data from leaks. Verify by calling the bank back yourself."),
]


# ---------------------------------------------------------------- selection

def _pick(pool, n, recent, rng):
    """Choose `n` questions from `pool`, preferring ones not seen recently.

    Unused questions come first (random order). Only when there are not enough
    unused ones are previously used questions repeated, oldest first.
    """
    fresh = [q for q in pool if q["id"] not in recent]
    rng.shuffle(fresh)
    chosen = fresh[:n]
    if len(chosen) < n:
        rank = {qid: i for i, qid in enumerate(recent)}      # lower = used longer ago
        used = sorted((q for q in pool if q["id"] in rank), key=lambda q: rank[q["id"]])
        chosen += used[:n - len(chosen)]
    return chosen


def _split(count):
    """Mixed quizzes: roughly a third each, extra question goes to Medium."""
    base = count // 3
    easy, hard = base, base
    medium = count - easy - hard
    return {EASY: easy, MEDIUM: medium, HARD: hard}


def build_quiz(difficulty, recent_ids=(), count=10, rng=None):
    """Return a fresh, shuffled list of quiz questions ready to send to the browser.

    Each item has: id, difficulty, topic, question, options (shuffled) and
    answer (the index of the correct option after shuffling), explanation.
    """
    rng = rng or random.Random()
    if difficulty not in DIFFICULTIES:
        difficulty = MIXED
    recent = list(recent_ids)

    if difficulty == MIXED:
        selected = []
        for level, n in _split(count).items():
            pool = [q for q in QUESTIONS if q["difficulty"] == level]
            selected += _pick(pool, n, recent, rng)
    else:
        pool = [q for q in QUESTIONS if q["difficulty"] == difficulty]
        selected = _pick(pool, count, recent, rng)

    rng.shuffle(selected)
    quiz = []
    for q in selected:
        options = list(q["options"])            # correct answer is first in the bank
        correct_text = options[0]
        rng.shuffle(options)
        quiz.append({"id": q["id"], "difficulty": q["difficulty"], "topic": q["topic"],
                     "question": q["question"], "options": options,
                     "answer": options.index(correct_text), "explanation": q["explanation"]})
    return quiz


def update_recent(recent_ids, quiz, keep=60):
    """Move this quiz's question ids to the 'most recent' end of the history."""
    ids = [q["id"] for q in quiz]
    history = [i for i in recent_ids if i not in ids] + ids
    return history[-keep:]
