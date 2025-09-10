from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.portfolio import Portfolio, Holding, Transaction
from app.models.user import User
from app.api.v1.auth import get_current_user
from app.schemas.portfolio import PortfolioCreate, PortfolioResponse, HoldingCreate, HoldingResponse
import asyncio
from app.services.fund_service import fund_service

router = APIRouter()

@router.get("/", response_model=List[PortfolioResponse])
def get_portfolios(
    client_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get portfolios for the current advisor"""
    query = db.query(Portfolio).join(Portfolio.client).filter(
        Portfolio.client.has(advisor_id=current_user.id)
    )
    
    if client_id:
        query = query.filter(Portfolio.client_id == client_id)
    
    portfolios = query.offset(skip).limit(limit).all()
    return portfolios

@router.post("/", response_model=PortfolioResponse)
def create_portfolio(
    portfolio_data: PortfolioCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new portfolio"""
    # Verify client belongs to current advisor
    from app.models.client import Client
    client = db.query(Client).filter(
        Client.id == portfolio_data.client_id,
        Client.advisor_id == current_user.id
    ).first()
    
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    db_portfolio = Portfolio(**portfolio_data.dict())
    db.add(db_portfolio)
    db.commit()
    db.refresh(db_portfolio)
    return db_portfolio

@router.get("/{portfolio_id}", response_model=PortfolioResponse)
def get_portfolio(
    portfolio_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific portfolio"""
    portfolio = db.query(Portfolio).join(Portfolio.client).filter(
        Portfolio.id == portfolio_id,
        Portfolio.client.has(advisor_id=current_user.id)
    ).first()
    
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    
    return portfolio

@router.post("/{portfolio_id}/holdings", response_model=HoldingResponse)
async def add_holding(
    portfolio_id: int,
    holding_data: HoldingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a new holding to portfolio"""
    # Verify portfolio belongs to current advisor
    portfolio = db.query(Portfolio).join(Portfolio.client).filter(
        Portfolio.id == portfolio_id,
        Portfolio.client.has(advisor_id=current_user.id)
    ).first()
    
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    
    # Get current NAV for the fund
    try:
        fund_data = await fund_service.fetch_fund_details(holding_data.fund_code)
        current_nav = float(fund_data.get('data', [{}])[0].get('nav', 0))
    except:
        current_nav = holding_data.purchase_nav
    
    # Calculate values
    current_value = holding_data.units * current_nav
    returns = current_value - holding_data.invested_amount
    returns_percentage = (returns / holding_data.invested_amount) * 100 if holding_data.invested_amount > 0 else 0
    
    db_holding = Holding(
        **holding_data.dict(),
        portfolio_id=portfolio_id,
        current_nav=current_nav,
        current_value=current_value,
        returns=returns,
        returns_percentage=returns_percentage
    )
    
    db.add(db_holding)
    db.commit()
    db.refresh(db_holding)
    
    # Update portfolio total value
    total_value = sum(holding.current_value for holding in portfolio.holdings)
    portfolio.total_value = total_value
    db.commit()
    
    return db_holding

@router.get("/{portfolio_id}/performance")
async def get_portfolio_performance(
    portfolio_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get portfolio performance metrics"""
    portfolio = db.query(Portfolio).join(Portfolio.client).filter(
        Portfolio.id == portfolio_id,
        Portfolio.client.has(advisor_id=current_user.id)
    ).first()
    
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    
    # Calculate performance metrics
    total_invested = sum(holding.invested_amount for holding in portfolio.holdings)
    total_current = sum(holding.current_value for holding in portfolio.holdings)
    total_returns = total_current - total_invested
    returns_percentage = (total_returns / total_invested) * 100 if total_invested > 0 else 0
    
    # Update portfolio metrics
    portfolio.total_returns = total_returns
    portfolio.total_returns_percentage = returns_percentage
    db.commit()
    
    return {
        'total_invested': total_invested,
        'total_current_value': total_current,
        'total_returns': total_returns,
        'returns_percentage': returns_percentage,
        'holdings_count': len(portfolio.holdings),
        'top_performers': [
            {
                'fund_name': holding.fund_name,
                'returns_percentage': holding.returns_percentage
            }
            for holding in sorted(portfolio.holdings, key=lambda x: x.returns_percentage, reverse=True)[:5]
        ]
    }

@router.post("/{portfolio_id}/rebalance")
async def rebalance_portfolio(
    portfolio_id: int,
    rebalance_data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get portfolio rebalancing recommendations"""
    portfolio = db.query(Portfolio).join(Portfolio.client).filter(
        Portfolio.id == portfolio_id,
        Portfolio.client.has(advisor_id=current_user.id)
    ).first()
    
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    
    # Simple rebalancing logic (can be enhanced with AI)
    total_value = portfolio.total_value
    target_allocations = rebalance_data.get('target_allocations', {})
    
    recommendations = []
    for holding in portfolio.holdings:
        current_allocation = (holding.current_value / total_value) * 100
        target_allocation = target_allocations.get(holding.fund_code, current_allocation)
        
        if abs(current_allocation - target_allocation) > 5:  # 5% threshold
            action = "BUY" if current_allocation < target_allocation else "SELL"
            amount_diff = (target_allocation - current_allocation) * total_value / 100
            
            recommendations.append({
                'fund_code': holding.fund_code,
                'fund_name': holding.fund_name,
                'current_allocation': round(current_allocation, 2),
                'target_allocation': target_allocation,
                'action': action,
                'amount': abs(amount_diff),
                'reason': f'Allocation drift of {abs(current_allocation - target_allocation):.1f}%'
            })
    
    return {
        'recommendations': recommendations,
        'total_portfolio_value': total_value,
        'rebalance_date': portfolio.last_rebalanced
    }