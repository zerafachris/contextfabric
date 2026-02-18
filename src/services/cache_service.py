"""Redis caching service for compiled contexts."""

import json
from typing import Optional, Dict, Any
import redis
from redis.exceptions import RedisError

from src.config.settings import settings


class CacheService:
    """Service for Redis caching."""

    def __init__(self):
        """Initialize Redis client."""
        try:
            self.redis_client = redis.from_url(
                settings.redis_url,
                decode_responses=True,
            )
            self.ttl = settings.redis_ttl
        except Exception:
            # Fallback if Redis is not available
            self.redis_client = None
            self.ttl = settings.redis_ttl

    def _make_key(self, user_id: int, repo_path: str, directory_path: Optional[str] = None) -> str:
        """Generate cache key.

        Args:
            user_id: User ID
            repo_path: Repository path
            directory_path: Optional directory path

        Returns:
            Cache key string
        """
        if directory_path:
            return f"context:{user_id}:{repo_path}:{directory_path}"
        return f"context:{user_id}:{repo_path}"

    async def get_context(
        self,
        user_id: int,
        repo_path: str,
        directory_path: Optional[str] = None,
    ) -> Optional[str]:
        """Get compiled context from cache.

        Args:
            user_id: User ID
            repo_path: Repository path
            directory_path: Optional directory path

        Returns:
            Cached context or None
        """
        if not self.redis_client:
            return None

        try:
            key = self._make_key(user_id, repo_path, directory_path)
            value = self.redis_client.get(key)
            return value
        except RedisError:
            return None

    async def set_context(
        self,
        user_id: int,
        repo_path: str,
        context: str,
        directory_path: Optional[str] = None,
        ttl: Optional[int] = None,
    ) -> None:
        """Cache compiled context.

        Args:
            user_id: User ID
            repo_path: Repository path
            context: Compiled context string
            directory_path: Optional directory path
            ttl: Time to live in seconds (uses default if None)
        """
        if not self.redis_client:
            return

        try:
            key = self._make_key(user_id, repo_path, directory_path)
            ttl = ttl or self.ttl
            self.redis_client.setex(key, ttl, context)
        except RedisError:
            # Silently fail if Redis is unavailable
            pass

    async def invalidate_context(
        self,
        user_id: Optional[int] = None,
        repo_path: Optional[str] = None,
        directory_path: Optional[str] = None,
    ) -> None:
        """Invalidate cached contexts.

        Args:
            user_id: User ID (None to invalidate all users)
            repo_path: Repository path (None to invalidate all repos)
            directory_path: Directory path (None to invalidate all directories)
        """
        if not self.redis_client:
            return

        try:
            if user_id and repo_path:
                # Invalidate specific context
                key = self._make_key(user_id, repo_path, directory_path)
                self.redis_client.delete(key)
            elif repo_path:
                # Invalidate all contexts for a repository
                pattern = f"context:*:{repo_path}:*"
                keys = self.redis_client.keys(pattern)
                if keys:
                    self.redis_client.delete(*keys)
            else:
                # Invalidate all contexts
                pattern = "context:*"
                keys = self.redis_client.keys(pattern)
                if keys:
                    self.redis_client.delete(*keys)
        except RedisError:
            pass

    async def invalidate_on_policy_update(
        self,
        repository_id: Optional[int] = None,
        directory_path: Optional[str] = None,
    ) -> None:
        """Invalidate cache when policy is updated.

        Args:
            repository_id: Repository ID
            directory_path: Directory path
        """
        # Invalidate all contexts for the affected repository
        # In a real implementation, we'd query the repository path
        await self.invalidate_context(repo_path=None)

