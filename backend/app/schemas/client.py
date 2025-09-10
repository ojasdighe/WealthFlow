from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from app.models.client import RiskProfile, KYCStatus

class ClientBase(BaseModel):
    name: str
    email: EmailStr
    phone: str
    risk_profile: RiskProfile = RiskProfile.MODERATE
    kyc_status: KYCStatus = KYCStatus.PENDING

class ClientCreate(ClientBase):
    date_of_birth: Optional[datetime] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    annual_income: Optional[float] = None

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    risk_profile: Optional[RiskProfile] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    annual_income: Optional[float] = None

class ClientResponse(ClientBase):
    id: int
    total_portfolio_value: float
    date_of_birth: Optional[datetime] = None
    address: Optional[str] = None
    occupation: Optional[str] = None
    annual_income: Optional[float] = None
    advisor_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class GoalBase(BaseModel):
    name: str
    target_amount: float
    target_date: datetime
    goal_type: str
    sip_amount: Optional[float] = None

class GoalCreate(GoalBase):
    pass

class GoalUpdate(BaseModel):
    name: Optional[str] = None
    target_amount: Optional[float] = None
    current_amount: Optional[float] = None
    target_date: Optional[datetime] = None
    sip_amount: Optional[float] = None

class GoalResponse(GoalBase):
    id: int
    client_id: int
    current_amount: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True