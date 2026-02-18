"""Authentication service."""

from typing import Optional
import hashlib
from sqlalchemy.orm import Session

from src.models.user import User
from src.config.database import get_db_context


class AuthService:
    """Service for authentication and authorization."""

    async def authenticate_api_key(self, api_key: str) -> Optional[User]:
        """Authenticate user by API key (Phase 1).

        Args:
            api_key: API key string

        Returns:
            User if authenticated, None otherwise
        """
        # Hash the API key for comparison
        api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        with get_db_context() as db:
            user = db.query(User).filter(
                User.api_key_hash == api_key_hash,
                User.is_active == True,
            ).first()

            return user

    async def authenticate_oidc(self, token: str) -> Optional[User]:
        """Authenticate user by OIDC token (Phase 3).

        Args:
            token: OIDC JWT token

        Returns:
            User if authenticated, None otherwise
        """
        # Phase 3 implementation
        # This will validate JWT token and extract user info
        raise NotImplementedError("OIDC authentication not yet implemented")

    def hash_api_key(self, api_key: str) -> str:
        """Hash an API key for storage.

        Args:
            api_key: Plain API key

        Returns:
            Hashed API key
        """
        return hashlib.sha256(api_key.encode()).hexdigest()

