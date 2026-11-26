from .lexicon import EN_STOP, ASPECT_WORDS, toks

# Common Hinglish/transliterated words that are NOT English
_HINGLISH_SIGNALS = {
    "bhai", "bro", "yaar", "yrr", "yr", "didi", "sir", "bhai", "acha", "accha",
    "nahi", "nhi", "hai", "hain", "mera", "meri", "mujhe", "kya", "kaisa",
    "bahut", "bohot", "boht", "ekdum", "zabardast", "mast", "bilkul", "sahi",
    "agar", "lekin", "aur", "wala", "wali", "wale", "phir", "toh", "tho",
    "koi", "kuch", "kitna", "kitne", "paise", "rupees", "rs", "lakh",
    "bata", "batao", "dena", "lena", "karna", "karo", "banao", "dekho",
    "acchi", "acha", "bura", "badhiya", "bekar", "bakwas",
}


def detect_language(text: str) -> str:
    """Returns 'en', 'other-script' (e.g. Devanagari), 'other-latin'
    (e.g. Hinglish / Spanish) or 'und'. English technical text with few stop-words is rescued by the
    aspect lexicon. Hinglish written in Latin script is classified as 'other-latin'."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "und"
    latin = sum(1 for c in letters if ord(c) < 0x250) / len(letters)
    if latin < 0.8:
        return "other-script"
    words = toks(text)
    if not words:
        return "und"
    stop = sum(w in EN_STOP for w in words) / len(words)
    tech = sum(w in ASPECT_WORDS for w in words) / len(words)
    # Penalise Hinglish signals: if many Hinglish words appear, classify as other-latin
    hinglish = sum(w in _HINGLISH_SIGNALS for w in words) / len(words)
    if hinglish >= 0.15:
        return "other-latin"
    # Raise the bar: require more English stop-words or technical terms
    return "en" if (stop >= 0.25 or tech >= 0.15) else "other-latin"
