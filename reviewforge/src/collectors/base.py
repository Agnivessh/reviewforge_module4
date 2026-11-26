import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from ..logger import get_logger

TIMEOUT = 15


class CollectorError(Exception):
    """A user-presentable failure (bad key, quota exceeded, ...)."""


def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=3, backoff_factor=1.0, status_forcelist=(429, 500, 502, 503, 504),
                  allowed_methods=frozenset(["GET", "POST"]))
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


class BaseCollector:
    name = "base"

    def __init__(self, session=None):
        self.session = session or make_session()
        self.log = get_logger(f"collector.{self.name}")

    def is_configured(self) -> tuple[bool, str]:
        return True, ""

    def collect(self, query: str, limit: int, progress=None) -> list:
        raise NotImplementedError

    def _say(self, progress, msg: str):
        self.log.info(msg)
        if progress:
            progress(msg)
