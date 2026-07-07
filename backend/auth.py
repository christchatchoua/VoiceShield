"""JWT-based authentication for the admin / MLOps console."""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)


def authenticate_admin(username: str, password: str) -> bool:
    """Verify admin credentials. In production, look these up in a user table
    with hashed passwords (passlib). This demo uses configured credentials."""
    return username == settings.admin_username and password == settings.admin_password


def create_access_token(subject: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "exp": expire, "role": "admin"}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def require_admin(token: Optional[str] = Depends(oauth2_scheme)) -> str:
    """Dependency that protects admin endpoints."""
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Admin authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exc
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        username: str = payload.get("sub")
        if username is None or payload.get("role") != "admin":
            raise credentials_exc
        return username
    except JWTError:
        raise credentials_exc
