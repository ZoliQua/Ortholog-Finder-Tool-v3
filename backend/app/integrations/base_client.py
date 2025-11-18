"""
Base API client with async HTTP, caching, retry, and rate limiting.

All external API clients inherit from this base. Features:
- httpx.AsyncClient for async HTTP
- Automatic retry with exponential backoff (tenacity)
- Response caching to api_cache DB table
- Rate limiting (configurable per client)
- Graceful degradation (return cached data if API is down)
"""

import hashlib
import logging
from datetime import datetime, timedelta

import httpx
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import settings
from app.models.cache import ApiCache

logger = logging.getLogger(__name__)


class BaseApiClient:
    """Base class for all external API integrations."""

    def __init__(self, base_url: str, source_name: str, default_cache_ttl: int | None = None):
        self.base_url = base_url.rstrip("/")
        self.source_name = source_name
        self.default_cache_ttl = default_cache_ttl or settings.cache_ttl_short
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(30.0, connect=10.0),
                headers={"Accept": "application/json", "User-Agent": "OrthologFinderTool/2.0"},
                follow_redirects=True,
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    def _cache_key(self, url: str, params: dict | None = None) -> str:
        """Generate a deterministic hash for cache lookup."""
        key_str = f"{url}|{sorted(params.items()) if params else ''}"
        return hashlib.sha256(key_str.encode()).hexdigest()

    async def _get_cached(self, db: AsyncSession, cache_hash: str) -> dict | None:
        """Look up a cached response. Returns None if not found or expired."""
        result = await db.execute(
            select(ApiCache).where(
                ApiCache.request_hash == cache_hash,
                ApiCache.expires_at > datetime.utcnow(),
            )
        )
        cached = result.scalar_one_or_none()
        if cached:
            logger.debug(f"Cache HIT for {self.source_name}: {cache_hash[:12]}...")
            return cached.response_data
        return None

    async def _set_cached(
        self, db: AsyncSession, cache_hash: str, url: str, data: dict, ttl: int | None = None
    ):
        """Store a response in cache."""
        ttl = ttl or self.default_cache_ttl
        expires_at = datetime.utcnow() + timedelta(seconds=ttl)

        # Upsert: delete old entry if exists, then insert
        await db.execute(delete(ApiCache).where(ApiCache.request_hash == cache_hash))
        cache_entry = ApiCache(
            endpoint_url=url,
            request_hash=cache_hash,
            response_data=data,
            expires_at=expires_at,
            source=self.source_name,
        )
        db.add(cache_entry)
        await db.flush()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        reraise=True,
    )
    async def _http_get(self, path: str, params: dict | None = None) -> httpx.Response:
        """Make an HTTP GET request with retry logic."""
        client = await self._get_client()
        response = await client.get(path, params=params)
        response.raise_for_status()
        return response

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
        reraise=True,
    )
    async def _http_post(self, path: str, data: dict | None = None, params: dict | None = None) -> httpx.Response:
        """Make an HTTP POST request with retry logic."""
        client = await self._get_client()
        response = await client.post(path, data=data, params=params)
        response.raise_for_status()
        return response

    async def get_cached(
        self,
        db: AsyncSession,
        path: str,
        params: dict | None = None,
        cache_ttl: int | None = None,
    ) -> dict | list | None:
        """
        GET with caching. Returns cached data if available, otherwise fetches from API.
        Falls back to expired cache if API is unreachable.
        """
        full_url = f"{self.base_url}/{path.lstrip('/')}"
        cache_hash = self._cache_key(full_url, params)

        # 1. Try cache first
        cached = await self._get_cached(db, cache_hash)
        if cached is not None:
            return cached

        # 2. Fetch from API
        try:
            response = await self._http_get(path, params=params)
            data = response.json()

            # 3. Store in cache
            await self._set_cached(db, cache_hash, full_url, data, cache_ttl)
            logger.info(f"Fetched and cached {self.source_name}: {path}")
            return data

        except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as e:
            logger.warning(f"API error for {self.source_name} {path}: {e}")

            # 4. Fallback: try expired cache
            result = await db.execute(
                select(ApiCache).where(ApiCache.request_hash == cache_hash)
            )
            expired_cache = result.scalar_one_or_none()
            if expired_cache:
                logger.info(f"Using expired cache for {self.source_name}: {path}")
                return expired_cache.response_data

            return None

    async def post_cached(
        self,
        db: AsyncSession,
        path: str,
        data: dict | None = None,
        params: dict | None = None,
        cache_ttl: int | None = None,
    ) -> dict | list | None:
        """POST with caching (for APIs like STRING that use POST for queries)."""
        full_url = f"{self.base_url}/{path.lstrip('/')}"
        cache_key_data = {**(params or {}), **(data or {})}
        cache_hash = self._cache_key(full_url, cache_key_data)

        cached = await self._get_cached(db, cache_hash)
        if cached is not None:
            return cached

        try:
            response = await self._http_post(path, data=data, params=params)
            result = response.json()
            await self._set_cached(db, cache_hash, full_url, result, cache_ttl)
            logger.info(f"Fetched and cached {self.source_name}: {path}")
            return result

        except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.ConnectError) as e:
            logger.warning(f"API error for {self.source_name} {path}: {e}")

            result = await db.execute(
                select(ApiCache).where(ApiCache.request_hash == cache_hash)
            )
            expired_cache = result.scalar_one_or_none()
            if expired_cache:
                logger.info(f"Using expired cache for {self.source_name}: {path}")
                return expired_cache.response_data

            return None


async def cleanup_expired_cache(db: AsyncSession) -> int:
    """Delete all expired cache entries. Returns count of deleted entries."""
    result = await db.execute(
        delete(ApiCache).where(ApiCache.expires_at < datetime.utcnow())
    )
    await db.flush()
    count = result.rowcount
    if count:
        logger.info(f"Cleaned up {count} expired cache entries")
    return count
