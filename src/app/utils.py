# src/app/utils.py
import re

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

_PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\d[-.\s]?){6,14}\d\b")


def mask_emails(text: str) -> str:
    if text is None:
        return ""
    s = str(text)
    s = _EMAIL_RE.sub("[EMAIL_REMOVED]", s)
    return s


def mask_phone_numbers(text: str) -> str:
    if text is None:
        return ""
    s = str(text)
    s = _PHONE_RE.sub("[PHONE_REMOVED]", s)
    return s


def clean_text(text):
    if text is None:
        return ""
    s = str(text)
    s = s.replace("\r", " ").replace("\n", " ")

    s = mask_emails(s)
    s = mask_phone_numbers(s)

    s = re.sub(r"https?://\S+|www\.\S+", "[URL]", s)

    s = " ".join(s.split())

    s = s.strip(" \t\n\r-:;,.")

    s = s.lower()

    return s


    

