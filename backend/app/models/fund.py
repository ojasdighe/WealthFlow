from sqlalchemy import Column, Integer, String, DateTime, Float, JSON, Text, Boolean
from sqlalchemy.sql import func

from app.core.database import Base

class MutualFund(Base):
    __tablename__ = "mutual_funds"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False, index=True)
    subcategory = Column(String, nullable=True)
    amc_name = Column(String, nullable=False, index=True)
    
    # Fund details
    nav = Column(Float, nullable=False)
    aum = Column(Float, nullable=True)  # Assets Under Management
    expense_ratio = Column(Float, nullable=True)
    exit_load = Column(String, nullable=True)
    minimum_investment = Column(Float, default=500.0)
    
    # Returns
    returns_1y = Column(Float, nullable=True)
    returns_3y = Column(Float, nullable=True)
    returns_5y = Column(Float, nullable=True)
    returns_inception = Column(Float, nullable=True)
    
    # Risk metrics
    risk_rating = Column(Float, nullable=True)
    beta = Column(Float, nullable=True)
    standard_deviation = Column(Float, nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    
    # Fund information
    fund_manager = Column(String, nullable=True)
    benchmark = Column(String, nullable=True)
    inception_date = Column(DateTime, nullable=True)
    
    # Additional data
    holdings_data = Column(JSON, nullable=True)  # Top holdings
    sector_allocation = Column(JSON, nullable=True)
    
    # Status flags
    is_active = Column(Boolean, default=True)
    last_updated = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    created_at = Column(DateTime, server_default=func.now())

class NavHistory(Base):
    __tablename__ = "nav_history"

    id = Column(Integer, primary_key=True, index=True)
    fund_code = Column(String, nullable=False, index=True)
    date = Column(DateTime, nullable=False, index=True)
    nav = Column(Float, nullable=False)
    
    created_at = Column(DateTime, server_default=func.now())

class FundAnalysis(Base):
    __tablename__ = "fund_analysis"

    id = Column(Integer, primary_key=True, index=True)
    fund_code = Column(String, nullable=False, index=True)
    analysis_type = Column(String, nullable=False)  # FUNDAMENTAL, TECHNICAL, SENTIMENT
    analysis_data = Column(JSON, nullable=False)
    confidence_score = Column(Float, nullable=True)
    generated_at = Column(DateTime, server_default=func.now())
    
    # AI model information
    model_used = Column(String, nullable=True)
    model_version = Column(String, nullable=True)

class FundPrediction(Base):
    __tablename__ = "fund_predictions"

    id = Column(Integer, primary_key=True, index=True)
    fund_code = Column(String, nullable=False, index=True)
    prediction_date = Column(DateTime, nullable=False)
    predicted_nav = Column(Float, nullable=False)
    confidence_interval_lower = Column(Float, nullable=True)
    confidence_interval_upper = Column(Float, nullable=True)
    model_used = Column(String, nullable=False)
    accuracy_score = Column(Float, nullable=True)
    
    created_at = Column(DateTime, server_default=func.now())