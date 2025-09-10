"""
Minimal User Model for Authentication
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.core.database import Base, SessionLocal
from typing import Optional

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=True)  # Nullable for Google users
    role = Column(String, default="advisor")
    is_active = Column(Boolean, default=True)
    picture = Column(String, nullable=True)
    email_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

def get_user_by_email(db, email: str) -> Optional[User]:
    """Get user by email"""
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db, user_id: int) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.id == user_id).first()

def create_user_record(db, name: str, email: str, hashed_password: str = None, role: str = "advisor", **kwargs):
    """Create a new user record"""
    db_user = User(
        name=name,
        email=email,
        hashed_password=hashed_password,
        role=role,
        picture=kwargs.get('picture'),
        email_verified=kwargs.get('email_verified', False)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
