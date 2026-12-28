"""Sign up, log in and log out."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.mail import send_code
from app.models import Account, LoginSession, PendingSignup, StudentProfile
router = APIRouter()
LOGIN_DAYS = 7
CODE_MINUTES = 10

class SignUp(BaseModel):
    email: str = Field(max_length=254, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
    password: str = Field(min_length=12, max_length=128)
    name: str = Field(min_length=2, max_length=80)
    gender: Literal['woman', 'man']
    city: Literal['Almaty', 'Astana']
    university: str = Field(min_length=2, max_length=120)


class LogIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


def hash_password(password, salt=None):
    
    salt = salt or secrets.token_hex(16)
    key = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=5)
    return salt + '$' + key.hex()
class Code(BaseModel):
    code: str = Field(pattern=r'^[0-9]{6}$')




def password_is_right(password, saved):
    salt = saved.split('$')[0]
    return secrets.compare_digest(hash_password(password, salt), saved)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def start_login(db, account_id, response):
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=LOGIN_DAYS)
    db.add(LoginSession(token_hash=hash_token(token), account_id=account_id, expires_at=expires_at))
    db.commit()
    response.set_cookie('session', token, max_age=LOGIN_DAYS * 24 * 60 * 60, httponly=True, samesite='lax')


def get_student(session: str | None = Cookie(None)):
    if not session:
        return None
    query = (
        select(StudentProfile)
        .join(Account, Account.id == StudentProfile.account_id)
        .join(LoginSession, LoginSession.account_id == Account.id)
        .where(
            LoginSession.token_hash == hash_token(session),
            LoginSession.expires_at > datetime.now(timezone.utc),
            Account.status == 'active',
        )
    )
    with SessionLocal() as db:
        return db.scalar(query)


def need_student(student=Depends(get_student)):
    if student is None:
        raise HTTPException(401, 'Please log in first.')
    return student


@router.get('/signup')
def signup_page():
    return FileResponse('app/static/signup.html')


@router.get('/login')
def login_page():
    return FileResponse('app/static/login.html')


@router.get('/verify')
def verify_page():
    return FileResponse('app/static/verify.html')


@router.post('/signup', status_code=201)
def sign_up(new: SignUp, response: Response):
    email = new.email.lower()
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.execute(select(func.pg_advisory_xact_lock(func.hashtext(email))))
        if db.scalar(select(Account).where(Account.email == email)):
            raise HTTPException(409, 'This email already has an account.')
        db.execute(delete(PendingSignup).where(PendingSignup.expires_at < now))
        waiting = db.scalars(select(PendingSignup).where(PendingSignup.email == email)).all()
        if len(waiting) >= 3:
            raise HTTPException(429, 'Too many codes. Please try again in 10 minutes.')

        code = f'{secrets.randbelow(1000000):06}'
        token = secrets.token_urlsafe(32)
        row = PendingSignup(
            token_hash=hash_token(token), code_hash=hash_password(code),
            expires_at=now + timedelta(minutes=CODE_MINUTES),
            email=email, password_hash=hash_password(new.password),
            name=new.name, gender=new.gender, city=new.city, university=new.university)
        db.add(row)
        db.commit()
        try:
            send_code(email, code)
        except OSError:
            db.delete(row)
            db.commit()
            raise HTTPException(502, 'We could not send the email. Please try again later.')
    response.set_cookie('pending', token, max_age=CODE_MINUTES * 60, httponly=True, samesite='lax')
    return {'status': 'code sent'}


@router.post('/verify')
def verify(answer: Code, response: Response, pending: str | None = Cookie(None)):
    if not pending:
        raise HTTPException(400, 'This code has ended. Please sign up again.')
    with SessionLocal() as db:
        new = db.get(PendingSignup, hash_token(pending), with_for_update=True)
        if new is None or new.expires_at < datetime.now(timezone.utc) or new.tries >= 5:
            raise HTTPException(400, 'This code has ended. Please sign up again.')
        if not password_is_right(answer.code, new.code_hash):
            new.tries += 1
            db.commit()
            raise HTTPException(400, 'Wrong code. Please try again.')

        account = Account(email=new.email, password_hash=new.password_hash)
        db.add(account)
        try:
            db.flush()
        except IntegrityError:
            raise HTTPException(409, 'This email already has an account.')
        db.add(StudentProfile(
            account_id=account.id, display_name=new.name, gender=new.gender,
            city=new.city, university=new.university, seeking_roommates=False))
        db.execute(delete(PendingSignup).where(PendingSignup.email == new.email))
        start_login(db, account.id, response)
    response.delete_cookie('pending')
    return {'status': 'ok'}


@router.post('/login')
def log_in(user: LogIn, response: Response):
    with SessionLocal() as db:
        account = db.scalar(select(Account).where(Account.email == user.email.strip().lower()))
        saved = account.password_hash if account else '!'
        if not password_is_right(user.password, saved) or account.status != 'active':
            raise HTTPException(401, 'Wrong email or password.')
        start_login(db, account.id, response)
    return {'status': 'ok'}


@router.post('/logout')
def log_out(response: Response, session: str | None = Cookie(None)):
    if session:
        with SessionLocal() as db:
            db.execute(delete(LoginSession).where(LoginSession.token_hash == hash_token(session)))
            db.commit()
    response.delete_cookie('session')
    return {'status': 'ok'}


@router.get('/me')
def me(student=Depends(get_student)):
    if student is None:
        return None
    return {'name': student.display_name}