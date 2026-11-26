from .lexicon import EN_STOP, ASPECT_WORDS, toks


def detect_language(text: str) -> str:
    """Cheap, dependency-free check. Returns 'en', 'other-script' (e.g. Devanagari), 'other-latin'
    (e.g. Hinglish / Spanish) or 'und'. English technical text with few stop-words is rescued by the
    aspect lexicon."""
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
    return "en" if (stop >= 0.2 or tech >= 0.15) else "other-latin"
