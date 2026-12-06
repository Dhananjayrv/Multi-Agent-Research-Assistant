"""
Authentication and authorization for the Multi-Agent Research Assistant.

Provides JWT-based authentication, API key authentication, and RBAC.
"""

import jwt
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import UUID

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from pydantic import BaseModel

from app.core.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Security schemes
bearer_scheme = HTTPBearer(auto_error=False)
api_key_scheme = APIKeyHeader(name="X-API-Key", auto_error=False)


class TokenData(BaseModel):
    """JWT token payload."""
    sub: str  # user_id
    email: Optional[str] = None
    roles: List[str] = Field(default_factory=list)
    exp: int
    iat: int


class User(BaseModel):
    """User model."""
    id: UUID
    email: str
    full_name: Optional[str] = None
    is_active: bool = True
    is_superuser: bool = False
    roles: List[str] = Field(default_factory=list)
    organization_id: Optional[UUID] = None


class APIKey(BaseModel):
    """API Key model."""
    key: str
    name: str
    user_id: UUID
    scopes: List[str] = Field(default_factory=list)
    expires_at: Optional[datetime] = None
    is_active: bool = True


# In-memory stores (replace with database in production)
_users: Dict[str, User] = {}
_api_keys: Dict[str, APIKey] = {}


def create_access_token(
    user_id: str,
    email: Optional[str] = None,
    roles: Optional[List[str]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create JWT access token."""
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode = {
        "sub": user_id,
        "email": email,
        "roles": roles or [],
        "exp": int(expire.timestamp()),
        "iat": int(datetime.utcnow().timestamp()),
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(
    user_id: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create JWT refresh token."""
    expire = datetime.utcnow() + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode = {
        "sub": user_id,
        "type": "refresh",
        "exp": int(expire.timestamp()),
        "iat": int(datetime.utcnow().timestamp()),
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[TokenData]:
    """Decode and validate JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return TokenData(**payload)
    except jwt.ExpiredSignatureError:
        return None
    except jwt.JWTError:
        return None


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    api_key: Optional[str] = Depends(api_key_scheme),
) -> User:
    """Get current authenticated user from JWT or API key."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Try API key first
    if api_key:
        api_key_obj = _api_keys.get(api_key)
        if api_key_obj and api_key_obj.is_active:
            if api_key_obj.expires_at and api_key_obj.expires_at < datetime.utcnow():
                raise HTTPException(status_code=401, detail="API key expired")
            # Create user from API key
            return User(
                id=api_key_obj.user_id,
                email=f"api-key-{api_key_obj.name}@mara.local",
                roles=api_key_obj.scopes,
            )

    # Try JWT token
    if credentials:
        token_data = decode_token(credentials.credentials)
        if token_data is None:
            raise credentials_exception

        user = _users.get(token_data.sub)
        if user is None:
            raise credentials_exception

        if not user.is_active:
            raise HTTPException(status_code=403, detail="User inactive")

        return user

    raise credentials_exception


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Get current active user."""
    if not current_user.is_active:
        raise HTTPException(status_code=403, detail="Inactive user")
    return current_user


def require_roles(*required_roles: str):
    """Dependency factory for role-based access control."""
    async def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.is_superuser:
            return current_user

        user_roles = set(current_user.roles)
        required = set(required_roles)

        if not required.issubset(user_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required roles: {required_roles}",
            )
        return current_user
    return role_checker


def create_api_key(
    user_id: UUID,
    name: str,
    scopes: List[str],
    expires_at: Optional[datetime] = None,
) -> APIKey:
    """Create a new API key."""
    import secrets
    key = f"mara_{secrets.token_urlsafe(32)}"
    api_key = APIKey(
        key=key,
        name=name,
        user_id=user_id,
        scopes=scopes,
        expires_at=expires_at,
    )
    _api_keys[key] = api_key
    return api_key


def revoke_api_key(key: str) -> bool:
    """Revoke an API key."""
    if key in _api_keys:
        _api_keys[key].is_active = False
        return True
    return False


def get_api_key_info(key: str) -> Optional[APIKey]:
    """Get API key info."""
    return _api_keys.get(key)