import re
import unicodedata
from ..collectors.utils import clean_text as _strip_html

URL = re.compile(r"(https?://\S+|www\.\S+)", re.I)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
MENTION = re.compile(r"(?<!\w)@\w+")
TIMESTAMP = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")      # YouTube "2:35" jump-links
REPEAT_CHAR = re.compile(r"(.)\1{3,}")                        # sooooo -> soo, !!!!! -> !!


def clean_for_nlp(text: str) -> str:
    """Normalise a raw review for the NLP models (the original text is kept untouched in `Review.text`)."""
    t = unicodedata.normalize("NFKC", text or "")
    t = _strip_html(t)
    for rx in (URL, EMAIL, MENTION, TIMESTAMP):
        t = rx.sub(" ", t)
    t = REPEAT_CHAR.sub(r"\1\1", t)
    t = re.sub(r"\s+", " ", t).strip(" -–—•*_~")
    return t
