"""Text normalisation, explainable rule triggers, and safe-action tips."""
import re
import unicodedata

ZERO_WIDTH = re.compile(r"[\u200b-\u200d\u2060\ufeff]")
# Separators used to split words to dodge filters, e.g. "K.Y.C" or "u-p-d-a-t-e".
SPLIT_LETTERS = re.compile(r"\b(?:[a-z][.\-_*|]){2,}[a-z]\b")
LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "@": "a", "$": "s", "!": "i"})


LEET_AS_L = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "@": "a", "$": "s", "!": "i"})
LEET_AS_I = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "@": "a", "$": "s", "!": "i"})


def normalize(text: str) -> str:
    """Lowercase, undo Unicode look-alikes, strip zero-width and split-letter tricks.

    Leetspeak is NOT applied here (it is ambiguous: '1' may be 'l' or 'i').
    find_triggers() checks both readings instead.
    """
    t = unicodedata.normalize("NFKC", str(text)).lower()
    t = ZERO_WIDTH.sub("", t)
    t = SPLIT_LETTERS.sub(lambda m: re.sub(r"[.\-_*|]", "", m.group(0)), t)
    return " ".join(t.split())


def _leet_variant(norm: str, table) -> str:
    """Apply a leet table only to tokens that mix letters with digits or symbols."""
    out = []
    for tok in norm.split():
        if re.search(r"[a-z]", tok) and re.search(r"[0-9@$!]", tok):
            tok = tok.translate(table)
        out.append(tok)
    return " ".join(out)


# Each rule: (category, regex). Negations like "do not share" are excluded by lookbehinds.
RULES = [
    ("KYC", r"\b(re-?)?kyc\b"),
    ("KYC", r"\bupdate (your )?(pan|aadhaar|details)\b"),
    ("Lottery/prize", r"\b(lottery|lucky draw|jackpot|inaam|kbc)\b"),
    ("Lottery/prize", r"\bwon (rs|₹)?\s?\d+"),
    ("Job", r"\b(work from home|part[- ]time job|job offer|earn rs \d+)\b"),
    ("Refund/reward", r"\b(refund|cashback|reward points)\b"),
    ("Urgency", r"\b(suspended|blocked|band ho jayega|deactivated|disconnect\w*|within \d+ hours|expires? today|urgent|turant)\b"),
    ("Secret request", r"(?<!not )(?<!never )\b(share|send|enter|provide|reply with|bhejein)\b[^.]{0,25}\b(otp|upi pin|pin|cvv|password|aadhaar|bank details)\b"),
    ("Link", r"(https?://\S+|\b[\w-]+\.(xyz|top|click|link|online|in/\w+)\b|bit\.ly/\S+)"),
]

TIPS = {
    "KYC": "Banks do not ask for KYC updates through SMS links. Visit your branch or use the official app.",
    "Lottery/prize": "You cannot win a lottery you did not enter. Never share bank details to 'claim' a prize.",
    "Job": "Legitimate employers never charge a registration or training fee before you start.",
    "Refund/reward": "Refunds arrive automatically. Never enter a UPI PIN to receive money.",
    "Urgency": "Scammers create panic. Pause, then call the number on your bank card, not the one in the message.",
    "Secret request": "Never share an OTP, UPI PIN or CVV with anyone, including 'bank staff'.",
    "Link": "Do not open unknown links. Type the bank's website yourself.",
}


def find_triggers(text: str):
    """Return (category, matched phrase) pairs. Rules run on the normalised text and on a
    digit-as-letter variant (e.g. 'exp1res' -> 'expires'), so both spellings are caught."""
    norm = normalize(text)
    variants = {norm, _leet_variant(norm, LEET_AS_L), _leet_variant(norm, LEET_AS_I)}
    hits = set()
    for form in variants:
        for category, pattern in RULES:
            for m in re.finditer(pattern, form):
                hits.add((category, m.group(0).strip()))
    return sorted(hits)


def categorise(triggers):
    """Pick the most specific category: a secret request outranks generic urgency."""
    order = ["Secret request", "KYC", "Lottery/prize", "Job", "Refund/reward", "Link", "Urgency"]
    cats = {c for c, _ in triggers}
    for c in order:
        if c in cats:
            return c
    return "None"
