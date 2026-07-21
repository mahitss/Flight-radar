import uuid
from fastapi import Depends, HTTPException, status, Request, Response
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime

from backend.app.core.db import get_db
from backend.app.core.security import decode_token
from backend.app.models.models import User, UserSession, AuditLog
from backend.app.core.redis_client import cache_manager

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """Dependency helper to validate JWT Access token and return the active User record."""
    if not token:
        # Check fallback cookie or query parameter
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or is invalid.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with this token does not exist."
        )
    # Validate session binding (sid) exists and is active
    session_id = payload.get("sid")
    if session_id:
        session = db.query(UserSession).filter(UserSession.session_id == session_id, UserSession.user_id == int(user_id)).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token session is invalid or has been revoked."
            )
        # Update last activity timestamp for session traceability
        try:
            session.last_activity = datetime.utcnow()
            db.add(session)
            db.commit()
        except Exception:
            db.rollback()
    return user

class RoleChecker:
    """FastAPI Dependency class to verify user role hierarchy restrictions (RBAC)."""
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. Your current tier is insufficient for this resource."
            )
        return current_user

def log_audit_action(user_id: int | None, action: str, ip: str | None, db: Session):
    """Utility helper to record security actions into the audit log."""
    try:
        log = AuditLog(
            user_id=user_id,
            action=action,
            ip_address=ip,
            timestamp=datetime.utcnow()
        )
        db.add(log)
        db.commit()
    except Exception as e:
        # Don't fail the primary transaction if logging fails
        db.rollback()

def rate_limiter(request: Request):
    """Redis-backed Token Bucket rate limiter (allows 60 requests per minute per IP)."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    key = f"rate_limit:{client_ip}"
    limit = 60
    window = 60
    
    try:
        # We query the Redis cache client directly
        current = cache_manager.client.get(key)
        if current and int(current) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Maximum 60 requests per minute."
            )
        
        # Increment request count
        cache_manager.client.incr(key)
        if not current:
            # Set time-to-live expiration window
            cache_manager.client.expire(key, window)
    except HTTPException:
        raise
    except Exception:
        # Graceful fallback: bypass rate limiting if Redis connection fails/mocked
        pass

