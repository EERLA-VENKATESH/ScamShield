"""URL features available BEFORE the page is opened. No page-content features (those leak the answer and are not available at click time)."""
import re
from urllib.parse import urlparse

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly"}
SUSPICIOUS_TLDS = {"xyz", "top", "click", "link", "online", "buzz", "tk", "ml"}
BANK_WORDS = re.compile(r"(sbi|hdfc|icici|axis|kotak|paytm|upi|kyc|refund|verify|secure|update)")


def url_signals(url: str):
    """Return a list of (signal, weight) pairs for a URL. Heuristic, not trained."""
    raw = url.strip()
    if not re.match(r"^[a-z]+://", raw, re.I):
        raw = "http://" + raw
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    signals = []
    if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
        signals.append(("IP address instead of a domain", 3))
    if host in SHORTENERS:
        signals.append(("Link shortener hides the destination", 2))
    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if tld in SUSPICIOUS_TLDS:
        signals.append((f"Unusual top-level domain .{tld}", 2))
    if host.count("-") >= 2:
        signals.append(("Many hyphens in domain", 1))
    if BANK_WORDS.search(host) and host.count(".") >= 1 and not host.endswith((".in", ".com")):
        signals.append(("Bank or payment word in a non-standard domain", 2))
    if host.count(".") >= 3:
        signals.append(("Deep subdomain chain", 1))
    if parsed.scheme == "http":
        signals.append(("No HTTPS", 1))
    if "@" in parsed.netloc:
        signals.append(("'@' in URL can hide the real host", 3))
    return signals
