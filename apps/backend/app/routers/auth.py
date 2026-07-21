import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from backend.app.core.db import get_db
from backend.app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    REFRESH_TOKEN_EXPIRE_SECONDS,
)
from backend.app.core.auth_utils import get_current_user, log_audit_action
from backend.app.core.redis_client import cache_manager
from backend.app.models.models import User, UserSession
from backend.app.schemas.schemas import UserCreate, UserLogin, UserSchema, Token

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserCreate, request: Request, db: Session = Depends(get_db)):
    """Register a new user tier account. Defaults to 'user' role."""
    # Check if email is registered
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )
        
    # Generate bcrypt hash
    hashed = get_password_hash(payload.password)
    
    # Create user
    user = User(
        email=payload.email,
        hashed_password=hashed,
        role="user",
        is_verified=False,
        created_at=datetime.utcnow()
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Audit log entry
    log_audit_action(user.id, "USER_REGISTERED", request.client.host if request.client else None, db)
    
    return user

@router.post("/login", response_model=Token)
def login_user(payload: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    """Authenticate credentials, create access/refresh tokens, and log session trace."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password credentials."
        )
        
    # Track session (for multi-device tracking and refresh token binding)
    session_id = str(uuid.uuid4())
    session = UserSession(
        user_id=user.id,
        session_id=session_id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "Unknown"),
        login_time=datetime.utcnow(),
        last_activity=datetime.utcnow()
    )
    db.add(session)
    db.commit()

    # Generate Tokens linked to session ID
    access_token = create_access_token(subject=user.id, role=user.role, session_id=session_id)
    refresh_token = create_refresh_token(subject=user.id, session_id=session_id)

    # Persist refresh token in Redis (session bound) for revocation and rotation
    try:
        cache_manager.client.set(f"refresh_token:{session_id}", refresh_token, ex=REFRESH_TOKEN_EXPIRE_SECONDS)
    except Exception:
        # Non-fatal: continue without Redis persistence (dev fallback)
        pass
    
    # Audit logging
    log_audit_action(user.id, "USER_LOGGED_IN", request.client.host if request.client else None, db)
    
    # Set secure HttpOnly cookie for refresh token to encourage using cookie-based rotation
    try:
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,
            samesite="lax",
            path="/api/v1/auth/refresh",
            max_age=REFRESH_TOKEN_EXPIRE_SECONDS
        )
    except Exception:
        # ignore cookie set issues in non-HTTP test contexts
        pass

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        role=user.role
    )

@router.post("/refresh", response_model=dict)
def refresh_access_token(request: Request, response: Response, refresh_token: str | None = None, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new access token."""
    # Allow token passed in body/query OR from secure cookie
    token = refresh_token or request.cookies.get("refresh_token")
    payload = decode_token(token) if token else None
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token."
        )
        
    user_id = payload.get("sub")
    session_id = payload.get("sid")
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is missing session binding."
        )

    session = db.query(UserSession).filter(UserSession.session_id == session_id, UserSession.user_id == int(user_id)).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token session is invalid or expired."
        )

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with this token does not exist."
        )
        
    session.last_activity = datetime.utcnow()
    db.add(session)
    db.commit()

    # Verify stored refresh token (prevent replay after rotation)
    try:
        stored = cache_manager.client.get(f"refresh_token:{session_id}")
    except Exception:
        stored = None

    if stored and stored != token:
        # The presented refresh token does not match the active one (it may have been rotated/revoked)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is no longer valid.")

    # Rotate refresh token: issue a fresh refresh token and replace stored value
    new_refresh_token = create_refresh_token(subject=user.id, session_id=session_id)
    try:
        cache_manager.client.set(f"refresh_token:{session_id}", new_refresh_token, ex=REFRESH_TOKEN_EXPIRE_SECONDS)
    except Exception:
        pass

    # Set rotated refresh token cookie
    try:
        response.set_cookie(
            key="refresh_token",
            value=new_refresh_token,
            httponly=True,
            secure=True,
            samesite="lax",
            path="/api/v1/auth/refresh",
            max_age=REFRESH_TOKEN_EXPIRE_SECONDS
        )
    except Exception:
        pass

    new_access_token = create_access_token(subject=user.id, role=user.role, session_id=session_id)
    return {"access_token": new_access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}

@router.post("/logout", status_code=status.HTTP_200_OK)
def logout_user(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Invalidate the current session (based on token) and remove associated refresh token."""
    # Determine session id from Authorization header or cookie
    auth_header = request.headers.get("authorization")
    sid = None
    if auth_header and auth_header.lower().startswith("bearer "):
        try:
            token = auth_header.split()[1]
            payload = decode_token(token)
            sid = payload.get("sid") if payload else None
        except Exception:
            sid = None

    # As a fallback, check cookie (less preferred for logout)
    if not sid:
        cookie_token = request.cookies.get("refresh_token")
        if cookie_token:
            payload = decode_token(cookie_token)
            sid = payload.get("sid") if payload else None

    # If we have a session id, remove session row and delete refresh token from Redis
    if sid:
        db.query(UserSession).filter(UserSession.session_id == sid, UserSession.user_id == current_user.id).delete()
        db.commit()
        try:
            cache_manager.client.delete(f"refresh_token:{sid}")
        except Exception:
            pass

    # Audit log
    log_audit_action(current_user.id, "USER_LOGGED_OUT", request.client.host if request.client else None, db)

    return {"message": "Logged out successfully."}

@router.get("/me", response_model=UserSchema)
def get_me(current_user: User = Depends(get_current_user)):
    """Fetch active session profile details."""
    return current_user


@router.post("/logout/all", status_code=status.HTTP_200_OK)
def logout_all_sessions(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Invalidate all sessions for the current user and remove refresh tokens."""
    sessions = db.query(UserSession).filter(UserSession.user_id == current_user.id).all()
    session_ids = [s.session_id for s in sessions]
    # Delete DB sessions
    db.query(UserSession).filter(UserSession.user_id == current_user.id).delete()
    db.commit()

    # Remove refresh tokens from Redis
    for sid in session_ids:
        try:
            cache_manager.client.delete(f"refresh_token:{sid}")
        except Exception:
            pass

    log_audit_action(current_user.id, "USER_LOGGED_OUT_ALL", request.client.host if request.client else None, db)
    return {"message": "Logged out from all devices."}
