"""Transparent rule-based spam scoring. Every triggered rule is stored in `Review.spam_flags`
so the UI (and your evaluation chapter) can explain why a review was dropped."""
import re
from .cleaning import URL, REPEAT_CHAR
from .lexicon import aspects_in, toks

PROMO = re.compile(r"\b(subscribe|sub4sub|check out my|my channel|giveaway|promo code|coupon|use my code|referral|"
                   r"discount code|click (the )?link|link in (my )?(bio|description)|buy now|order now|free gift|"
                   r"earn money|work from home|follow me)\b", re.I)
CONTACT = re.compile(r"(\b\d{10}\b|\+\d{1,3}[\s-]?\d{8,}|\b(whatsapp|telegram|dm me)\b)", re.I)
BOT = re.compile(r"(i am a bot|this action was performed automatically|beep boop)", re.I)
GENERIC = re.compile(r"^(first|nice|good|great|awesome|amazing|wow|lol|cool|best|superb)\b[\w\s!.,]*$", re.I)

COPY_PASTE_WEIGHT = 0.6      # added by the pipeline when >=3 different authors posted near-identical text


def score_spam(raw: str, clean: str) -> tuple[float, list[str]]:
    flags, score = [], 0.0

    def hit(flag, w):
        nonlocal score
        flags.append(flag)
        score += w

    if BOT.search(raw):
        hit("bot_signature", 0.9)
    if URL.search(raw):
        hit("link", 0.45)
    if PROMO.search(raw):
        hit("promo_phrase", 0.5)
    if CONTACT.search(raw):
        hit("contact_info", 0.5)

    letters = [c for c in clean if c.isalpha()]
    if len(letters) >= 15 and sum(c.isupper() for c in letters) / len(letters) > 0.6:
        hit("all_caps", 0.25)
    if REPEAT_CHAR.search(raw) or re.search(r"[!?]{4,}", raw):
        hit("char_repetition", 0.15)
    non_space = [c for c in raw if not c.isspace()]
    if non_space and sum(c.isalpha() for c in non_space) / len(non_space) < 0.5:
        hit("low_text_ratio", 0.3)
    words = toks(clean)
    if len(words) >= 8 and len(set(words)) / len(words) < 0.4:
        hit("repetitive_words", 0.3)
    if len(words) <= 7 and GENERIC.match(clean) and not aspects_in(clean):
        hit("generic_praise", 0.3)
    return min(score, 1.0), flags
