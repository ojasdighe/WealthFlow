from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class PortfolioBase(BaseModel):
    name: str
    client_id: int

class PortfolioCreate(PortfolioBase):
    pass

class PortfolioUpdate(BaseModel):
    name: Optional[str] = None

class HoldingBase(BaseModel):
    fund_code: str
    fund_name: str
    units: float
    invested_amount: float
    purchase_nav: float
    purchase_date: datetime

class HoldingCreate(HoldingBase):
    pass

class HoldingResponse(HoldingBase):
    id: int
    portfolio_id: int
    current_nav: float
    current_value: float
    returns: float
    returns_percentage: float
    allocation_percentage: float
    created_at: datetime

    class Config:
        from_attributes = True

class PortfolioResponse(PortfolioBase):
    id: int
    total_value: float
    total_returns: float
    total_returns_percentage: float
    last_rebalanced: Optional[datetime] = None
    holdings: List[HoldingResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True