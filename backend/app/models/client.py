from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Enum, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum as PyEnum

from app.core.database import Base

class RiskProfile(PyEnum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"

class KYCStatus(PyEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String, nullable=False)
    risk_profile = Column(Enum(RiskProfile), default=RiskProfile.MODERATE)
    kyc_status = Column(Enum(KYCStatus), default=KYCStatus.PENDING)
    total_portfolio_value = Column(Float, default=0.0)
    
    # Additional client information
    date_of_birth = Column(DateTime, nullable=True)
    address = Column(Text, nullable=True)
    occupation = Column(String, nullable=True)
    annual_income = Column(Float, nullable=True)
    
    # Risk assessment data
    risk_assessment_data = Column(JSON, nullable=True)
    kyc_documents = Column(JSON, nullable=True)
    
    # Relationships
    advisor_id = Column(Integer, ForeignKey("users.id"))
    advisor = relationship("User", back_populates="clients")
    portfolios = relationship("Portfolio", back_populates="client")
    goals = relationship("InvestmentGoal", back_populates="client")
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class InvestmentGoal(Base):
    __tablename__ = "investment_goals"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    name = Column(String, nullable=False)
    target_amount = Column(Float, nullable=False)
    current_amount = Column(Float, default=0.0)
    target_date = Column(DateTime, nullable=False)
    goal_type = Column(String, nullable=False)  # retirement, education, house, etc.
    sip_amount = Column(Float, nullable=True)
    allocated_funds = Column(JSON, nullable=True)  # List of fund codes
    
    # Relationships
    client = relationship("Client", back_populates="goals")
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())