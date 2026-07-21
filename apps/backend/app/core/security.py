import logging
import jwt
import bcrypt
import uuid
import secrets
from datetime import datetime, timedelta
from typing import Union, Any
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

# Security configurations
_development_secret = secrets.token_urlsafe(48)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7
REFRESH_TOKEN_EXPIRE_SECONDS = REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600

def _secret_key() -> str:
    if settings.JWT_SECRET_KEY:
        return settings.JWT_SECRET_KEY
    if settings.ENVIRONMENT.lower() in {"production", "staging"}:
        raise RuntimeError("JWT_SECRET_KEY must be configured outside development")
    return _development_secret

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check plain password against stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception as e:
        logger.error(f"Password verification failure: {e}")
        return False

def get_password_hash(password: str) -> str:
    """Generate bcrypt hash for password."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")

def create_access_token(subject: Union[str, Any], role: str, session_id: str | None = None, expires_delta: timedelta = None) -> str:
    """Create short-lived JWT Access Token."""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "role": role,
        "type": "access"
    }
    if session_id:
        to_encode["sid"] = session_id

    return jwt.encode(to_encode, _secret_key(), algorithm=ALGORITHM)

def create_refresh_token(subject: Union[str, Any], session_id: str, expires_delta: timedelta = None) -> str:
    """Create long-lived JWT Refresh Token."""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "sid": session_id,
        "type": "refresh",
        "jti": str(uuid.uuid4()),
        "iat": datetime.utcnow().timestamp()
    }
    return jwt.encode(to_encode, _secret_key(), algorithm=ALGORITHM)

def decode_token(token: str) -> dict | None:
    """Decode JWT token and verify signature & expiration."""
    try:
        payload = jwt.decode(token, _secret_key(), algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("JWT validation failed: Token has expired.")
        return None
    except jwt.PyJWTError as e:
        logger.warning(f"JWT validation failed: Invalid token format ({e}).")
        return None
