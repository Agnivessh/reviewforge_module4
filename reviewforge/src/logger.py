import logging
from logging.handlers import RotatingFileHandler
from .paths import LOG_DIR, ensure_dirs

_configured = False


def setup_logging(level=logging.INFO):
    global _configured
    if _configured:
        return
    ensure_dirs()
    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
    root = logging.getLogger("reviewforge")
    root.setLevel(level)
    fh = RotatingFileHandler(LOG_DIR / "reviewforge.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    root.addHandler(fh)
    root.addHandler(sh)
    _configured = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"reviewforge.{name}")
