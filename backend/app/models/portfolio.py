from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base

class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    name = Column(String, nullable=False)
    total_value = Column(Float, default=0.0)
    last_rebalanced = Column(DateTime, nullable=True)
    
    # Performance metrics (cached for quick access)
    total_returns = Column(Float, default=0.0)
    total_returns_percentage = Column(Float, default=0.0)
    xirr = Column(Float, nullable=True)
    alpha = Column(Float, nullable=True)
    beta = Column(Float, nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)
    
    # Additional portfolio data
    benchmark = Column(String, default="NIFTY50")
    allocation_strategy = Column(JSON, nullable=True)
    rebalancing_frequency = Column(String, default="quarterly")
    
    # Relationships
    client = relationship("Client", back_populates="portfolios")
    holdings = relationship("Holding", back_populates="portfolio", cascade="all, delete-orphan")
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class Holding(Base):
    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"))
    fund_code = Column(String, nullable=False)
    fund_name = Column(String, nullable=False)
    units = Column(Float, nullable=False)
    invested_amount = Column(Float, nullable=False)
    current_nav = Column(Float, nullable=False)
    current_value = Column(Float, nullable=False)
    returns = Column(Float, default=0.0)
    returns_percentage = Column(Float, default=0.0)
    allocation_percentage = Column(Float, default=0.0)
    
    # Purchase details
    purchase_date = Column(DateTime, nullable=False)
    purchase_nav = Column(Float, nullable=False)
    
    # Relationships
    portfolio = relationship("Portfolio", back_populates="holdings")
    
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"))
    fund_code = Column(String, nullable=False)
    transaction_type = Column(String, nullable=False)  # BUY, SELL, DIVIDEND
    units = Column(Float, nullable=False)
    nav = Column(Float, nullable=False)
    amount = Column(Float, nullable=False)
    transaction_date = Column(DateTime, nullable=False)
    folio_number = Column(String, nullable=True)
    
    # Additional transaction data
    charges = Column(Float, default=0.0)
    tax = Column(Float, default=0.0)
    stamp_duty = Column(Float, default=0.0)
    
    created_at = Column(DateTime, server_default=func.now())