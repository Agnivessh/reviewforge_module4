"""Small shared word lists (reused by Module 6 for aspect-based sentiment)."""
import re

ASPECT_LEXICON = {
    "battery":     ["battery", "charging", "charge", "charger", "mah", "backup", "standby"],
    "camera":      ["camera", "cameras", "photo", "photos", "picture", "pictures", "video", "zoom", "selfie", "lens", "megapixel", "portrait", "night"],
    "display":     ["display", "screen", "amoled", "oled", "brightness", "refresh", "resolution", "panel", "bezel"],
    "performance": ["performance", "processor", "chipset", "snapdragon", "bionic", "tensor", "dimensity", "lag", "laggy", "smooth",
                    "fast", "slow", "gaming", "fps", "benchmark", "benchmarks", "ram", "multitasking", "heating", "heat", "thermal",
                    "throttling", "hang"],
    "price":       ["price", "priced", "cost", "expensive", "cheap", "value", "money", "worth", "affordable", "overpriced", "budget"],
    "design":      ["design", "build", "weight", "heavy", "light", "slim", "premium", "plastic", "glass", "metal", "grip", "finish"],
    "software":    ["software", "update", "updates", "android", "ios", "oxygenos", "oneui", "ui", "bloatware", "ads", "bugs", "bug", "os"],
    "audio":       ["speaker", "speakers", "sound", "audio", "stereo", "bass", "volume", "haptics", "vibration"],
}
ASPECT_WORDS = {w: a for a, ws in ASPECT_LEXICON.items() for w in ws}

EN_STOP = set("""a an the and or but if so as at by for from in into of on to with without about over after before than then
is are was were be been being am do does did done have has had having can could would should will shall may might must
i me my mine we us our you your he him his she her it its they them their this that these those there here
not no nor very too also just only really still even much more most some any all each every both few other such own same
what which who whom when where why how out up down off again once because while during until against between
i'm i've i'd i'll it's don't doesn't didn't isn't wasn't can't won't im ive dont doesnt didnt isnt cant wont
""".split())

_TOKEN = re.compile(r"[a-z0-9]+")


def toks(text: str) -> list[str]:
    return _TOKEN.findall((text or "").lower())


def aspects_in(text: str) -> set[str]:
    return {ASPECT_WORDS[t] for t in toks(text) if t in ASPECT_WORDS}
