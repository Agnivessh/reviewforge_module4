"""Runs every enabled collector in parallel, with caching and per-source status reporting."""
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, asdict

from ..logger import get_logger
from ..models import Review
from .base import CollectorError
from .flipkart import FlipkartCollector
from .reddit import RedditCollector
from .youtube import YouTubeCollector

log = get_logger("collector.manager")

REGISTRY = {"youtube": YouTubeCollector, "reddit": RedditCollector, "flipkart": FlipkartCollector}


@dataclass
class SourceResult:
    status: str = "skipped"          # ok | empty | skipped | failed
    count: int = 0
    from_cache: bool = False
    error: str = ""
    seconds: float = 0.0


@dataclass
class CollectionResult:
    reviews: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)

    def summary(self) -> dict:
        return {k: asdict(v) for k, v in self.sources.items()}


def collect_reviews(query: str, settings, db, progress=None, registry=None) -> CollectionResult:
    registry = registry or REGISTRY
    limit = settings.max_reviews_per_source
    result = CollectionResult()
    jobs = {}
    for name, enabled in settings.sources.items():
        if not enabled:
            continue
        if name not in registry:
            result.sources[name] = SourceResult("skipped", error="collector not available in this version")
        else:
            jobs[name] = registry[name]()

    def run(name, collector):
        t0 = time.time()
        ok, why = collector.is_configured()
        if not ok:
            return name, [], SourceResult("skipped", error=why)
        cache_key = f"{query}|{limit}"
        cached = db.cache_get(name, cache_key, settings.cache_ttl_hours)
        if cached is not None:
            revs = [Review(**d) for d in cached]
            if progress:
                progress(f"{name.title()}: {len(revs)} reviews from cache")
            return name, revs, SourceResult("ok", len(revs), True, seconds=time.time() - t0)
        try:
            revs = collector.collect(query, limit, progress)
        except CollectorError as e:
            log.warning("%s failed: %s", name, e)
            return name, [], SourceResult("failed", error=str(e), seconds=time.time() - t0)
        except Exception as e:                               # noqa: BLE001 - never let one source kill the run
            log.exception("%s crashed", name)
            return name, [], SourceResult("failed", error=f"{type(e).__name__}: {e}", seconds=time.time() - t0)
        if revs:
            db.cache_set(name, cache_key, [asdict(r) for r in revs])
        return name, revs, SourceResult("ok" if revs else "empty", len(revs), False, seconds=time.time() - t0)

    if jobs:
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            for name, revs, sr in pool.map(lambda kv: run(*kv), jobs.items()):
                result.reviews += revs
                result.sources[name] = sr
    log.info("collected %d reviews for %r: %s", len(result.reviews), query,
             {k: (v.status, v.count) for k, v in result.sources.items()})
    return result
