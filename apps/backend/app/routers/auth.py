import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from backend.app.core.db import get_db
from backend.app.core.security import (
    get_password_hash, 
    verify_password, 
    create_access_token, 
    create_refresh_token, 
    decode_token
)
from backend.app.core.auth_utils import get_current_user, log_audit_action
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
def login_user(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    """Authenticate credentials, create access/refresh tokens, and log session trace."""
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password credentials."
        )
        
    # Generate Tokens
    access_token = create_access_token(subject=user.id, role=user.role)
    refresh_token = create_refresh_token(subject=user.id)
    
    # Track session (for multi-device tracking)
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
    
    # Audit logging
    log_audit_action(user.id, "USER_LOGGED_IN", request.client.host if request.client else None, db)
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        role=user.role
    )

@router.post("/refresh", response_model=dict)
def refresh_access_token(refresh_token: str, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new access token."""
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token."
        )
        
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with this token does not exist."
        )
        
    new_access_token = create_access_token(subject=user.id, role=user.role)
    return {"access_token": new_access_token, "token_type": "bearer"}

@router.post("/logout", status_code=status.HTTP_200_OK)
def logout_user(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Invalidate all active user sessions and log action."""
    # Delete sessions
    db.query(UserSession).filter(UserSession.user_id == current_user.id).delete()
    db.commit()
    
    # Audit log
    log_audit_action(current_user.id, "USER_LOGGED_OUT", request.client.host if request.client else None, db)
    
    return {"message": "Logged out successfully from all devices."}

@router.get("/me", response_model=UserSchema)
def get_me(current_user: User = Depends(get_current_user)):
    """Fetch active session profile details."""
    return current_user
