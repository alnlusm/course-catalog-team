import logging
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

import ratelimit
import services
from db import get_db
from models import User
from schemas import CamelModel, Token
from security import (
    DUMMY_HASH,
    create_access_token,
    password_hash,
    read_access_token,
)

SessionDep = Annotated[Session, Depends(get_db)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)

router = APIRouter(prefix="/auth", tags=["auth"])

log = logging.getLogger("catalog")


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


class RegisterIn(CamelModel):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=15, max_length=128)


@router.post("/register", response_model=Token, status_code=201)
def register(data: RegisterIn, db: SessionDep):
    user = services.register(
        db,
        name=data.name.strip(),
        email=data.email.lower(),
        password_hash=password_hash.hash(data.password),
    )
    return Token(access_token=create_access_token(user.id))


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    hashed = user.password_hash if user else DUMMY_HASH
    valid = password_hash.verify(password, hashed)
    return user if user and valid else None


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: SessionDep):
    email = form.username.lower()
    ratelimit.check_login_allowed(email)
    user = authenticate(db, email, form.password)
    if user is None:
        ratelimit.record_failure(email)
        log.warning("failed sign-in for %s", email)
        raise unauthorized("Incorrect email or password")
    ratelimit.reset(email)
    return Token(access_token=create_access_token(user.id))


def get_optional_user(
    request: Request,
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: SessionDep,
) -> User | None:
    if token is None:
        return None
    try:
        user_id = read_access_token(token)
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid or expired token") from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized("Invalid or expired token")
    request.state.user_id = user.id
    return user


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise unauthorized("Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin role required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def can_access_student(user: User, student_id: int) -> bool:
    return user.role == "admin" or user.student_id == student_id


OptionalUser = Annotated[User | None, Depends(get_optional_user)]
