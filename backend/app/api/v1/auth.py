from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from typing import Dict

from app.core.database import get_db
from app.models.user import get_user_by_email, create_user_record
from app.core.security import (
    authenticate_user,
    get_current_user,
    verify_google_id_token,
    create_access_token,
    get_password_hash
)
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

# ----------------- Pydantic Models -----------------
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str = "advisor"

class GoogleLoginRequest(BaseModel):
    id_token: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    role: str
    is_active: bool

# ---------------- Login (Email + Password) ----------------
@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Incorrect username or password"
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
def read_users_me(current_user = Depends(get_current_user)):
    return current_user

# ---------------- Register ----------------
@router.post("/register", response_model=Dict[str, str])
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    existing_user = get_user_by_email(db, user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Email already registered"
        )

    hashed_password = get_password_hash(user_data.password)
    user = create_user_record(
        db, 
        email=user_data.email, 
        hashed_password=hashed_password,
        full_name=user_data.name,
        role=user_data.role
    )

    return {"message": "User created successfully", "id": str(user.id)}

# ---------------- Google Login ----------------
@router.post("/google-login", response_model=Token)
def google_login(request: GoogleLoginRequest, db: Session = Depends(get_db)):
    google_info = verify_google_id_token(request.id_token, settings.GOOGLE_CLIENT_ID)
    if not google_info or not google_info.get("email_verified"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Invalid Google ID token"
        )

    user = get_user_by_email(db, google_info["email"])
    if not user:
        user = create_user_record(
            db,
            email=google_info["email"],
            full_name=google_info.get("name"),
            profile_pic=google_info.get("picture"),
            is_google_user=True,
        )

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}