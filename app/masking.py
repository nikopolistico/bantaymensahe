"""Removes personal details from a message before it is classified or stored."""
import re

URL_RE = re.compile(
    r"(?i)\b((?:https?://|www\.)\S+|(?:[a-z0-9-]+\.)+(?:com|net|org|ph|xyz|top|info|site|online|link|ly|me|cc|io|app|shop|vip|club)(?:/\S*)?)"
)
EMAIL_RE = re.compile(r"(?i)\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
# Philippine mobile and landline numbers: 09XXXXXXXXX, +639XXXXXXXXX, 639XXXXXXXXX, with spaces or dashes.
PHONE_RE = re.compile(r"(?<!\d)(?:\+?63[\s-]?|0)9\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)")
# Long digit runs such as account, card, or reference numbers.
LONG_NUM_RE = re.compile(r"(?<!\d)\d{6,}(?!\d)")
# Short codes such as one-time passwords (4-6 digits).
CODE_RE = re.compile(r"(?<![\d.,])\d{4,5}(?![\d.,])")
# Salutations followed by a capitalised name, e.g. "Hi Maria," or "Dear Juan Dela Cruz".
NAME_RE = re.compile(r"\b(Hi|Hello|Dear|Hoy|Uy|Sir|Maam|Ma'am|Gng\.?|G\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})")


def extract_urls(text: str) -> list[str]:
    return [m.group(0) for m in URL_RE.finditer(text)]


def mask(text: str) -> str:
    """Return the message with personal details replaced by tokens.

    URLs are kept as a <URL:domain> token so the warning-sign rules can still
    judge the link, but any path or query (which may carry personal data) is dropped.
    """
    def url_token(m: re.Match) -> str:
        raw = m.group(0)
        host = re.sub(r"(?i)^(https?://)?(www\.)?", "", raw).split("/")[0].split("?")[0].lower()
        return f"<URL:{host}>"

    out = EMAIL_RE.sub("<EMAIL>", text)
    out = URL_RE.sub(url_token, out)
    out = PHONE_RE.sub("<PHONE>", out)
    out = LONG_NUM_RE.sub("<NUMBER>", out)
    out = CODE_RE.sub("<CODE>", out)
    out = NAME_RE.sub(lambda m: f"{m.group(1)} <NAME>", out)
    return out
