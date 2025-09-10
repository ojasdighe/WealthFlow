from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.services.fund_service import fund_service
from app.models.fund import MutualFund, NavHistory, FundAnalysis
import asyncio

router = APIRouter()

@router.get("/search")
async def search_funds(
    query: Optional[str] = Query(None, description="Search query"),
    category: Optional[str] = Query(None, description="Fund category"),
    limit: int = Query(50, description="Number of results"),
    db: Session = Depends(get_db)
):
    """Search mutual funds with filters"""
    try:
        funds = await fund_service.search_funds(query, category, limit)
        return {"funds": funds, "total": len(funds)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scheme_code}")
async def get_fund_details(scheme_code: str, db: Session = Depends(get_db)):
    """Get detailed fund information"""
    try:
        fund_data = await fund_service.fetch_fund_details(scheme_code)
        if not fund_data:
            raise HTTPException(status_code=404, detail="Fund not found")
        
        # Get NAV history for metrics calculation
        nav_history = await fund_service.get_nav_history(scheme_code, 1000)
        metrics = fund_service.calculate_fund_metrics(nav_history)
        
        # Combine data
        fund_info = fund_data.get('meta', {})
        fund_info.update(metrics)
        fund_info['nav_history'] = nav_history[:30]  # Last 30 days
        
        return fund_info
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scheme_code}/nav-history")
async def get_nav_history(
    scheme_code: str, 
    days: int = Query(365, description="Number of days"),
    db: Session = Depends(get_db)
):
    """Get NAV history for a fund"""
    try:
        nav_history = await fund_service.get_nav_history(scheme_code, days)
        return nav_history
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{scheme_code}/predict")
async def predict_nav(
    scheme_code: str,
    days_ahead: int = Query(30, description="Days to predict ahead"),
    db: Session = Depends(get_db)
):
    """Predict future NAV using AI models"""
    try:
        nav_history = await fund_service.get_nav_history(scheme_code, 1000)
        predictions = fund_service.predict_nav(nav_history, days_ahead)
        return predictions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scheme_code}/analysis")
async def get_fund_analysis(scheme_code: str, db: Session = Depends(get_db)):
    """Get comprehensive fund analysis"""
    try:
        # Get fund details
        fund_data = await fund_service.fetch_fund_details(scheme_code)
        fund_name = fund_data.get('meta', {}).get('scheme_name', '')
        
        # Get various analyses
        nav_history = await fund_service.get_nav_history(scheme_code, 1000)
        metrics = fund_service.calculate_fund_metrics(nav_history)
        sentiment = await fund_service.analyze_fund_sentiment(fund_name)
        predictions = fund_service.predict_nav(nav_history, 30)
        
        return {
            'fund_info': fund_data.get('meta', {}),
            'performance_metrics': metrics,
            'sentiment_analysis': sentiment,
            'predictions': predictions,
            'analysis_date': fund_data.get('meta', {}).get('last_updated', '')
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scheme_code}/peer-comparison")
async def get_peer_comparison(scheme_code: str, db: Session = Depends(get_db)):
    """Get peer comparison for a fund"""
    try:
        # Get fund details
        fund_data = await fund_service.fetch_fund_details(scheme_code)
        fund_name = fund_data.get('meta', {}).get('scheme_name', '')
        
        # Extract category from fund name (simplified approach)
        category = None
        if 'Large Cap' in fund_name:
            category = 'Large Cap'
        elif 'Mid Cap' in fund_name:
            category = 'Mid Cap'
        elif 'Small Cap' in fund_name:
            category = 'Small Cap'
        elif 'ELSS' in fund_name:
            category = 'ELSS'
        
        if category:
            peer_funds = await fund_service.search_funds('', category, 10)
            return {
                'category': category,
                'peer_funds': peer_funds,
                'comparison_metrics': 'Detailed comparison would be implemented here'
            }
        
        return {'message': 'Category not identified for peer comparison'}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/categories")
async def get_fund_categories():
    """Get available fund categories"""
    categories = [
        'Large Cap', 'Mid Cap', 'Small Cap', 'Multi Cap', 'Flexi Cap',
        'ELSS', 'Debt', 'Hybrid', 'Index', 'Sectoral', 'Thematic'
    ]
    return categories

@router.get("/amcs")
async def get_amcs():
    """Get list of AMCs"""
    amcs = [
        'HDFC', 'ICICI Prudential', 'SBI', 'Axis', 'Kotak', 'Nippon India',
        'Aditya Birla Sun Life', 'UTI', 'DSP', 'Franklin Templeton'
    ]
    return amcs