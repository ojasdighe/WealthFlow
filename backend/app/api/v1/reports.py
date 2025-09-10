from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, Any
from app.core.database import get_db
from app.models.user import User
from app.api.v1.auth import get_current_user
from app.services.report_service import report_service
from app.services.fund_service import fund_service

router = APIRouter()

@router.post("/generate-fund-report")
async def generate_fund_report(
    scheme_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate comprehensive mutual fund report"""
    try:
        # Get fund data
        fund_data = await fund_service.fetch_fund_details(scheme_code)
        if not fund_data:
            raise HTTPException(status_code=404, detail="Fund not found")
        
        # Get fund analysis
        nav_history = await fund_service.get_nav_history(scheme_code, 1000)
        analysis_data = {
            'performance_metrics': fund_service.calculate_fund_metrics(nav_history),
            'peer_comparison': {}  # Placeholder
        }
        
        # Generate report
        report = await report_service.generate_fund_report(fund_data, analysis_data)
        
        return report
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate-market-report")
async def generate_market_report(
    current_user: User = Depends(get_current_user)
):
    """Generate AI-based market insights and outlook report"""
    try:
        report = await report_service.generate_market_insights_report()
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate-portfolio-report")
async def generate_portfolio_report(
    portfolio_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate comprehensive portfolio report"""
    try:
        # Get portfolio data (placeholder - would fetch from database)
        portfolio_data = {
            'id': portfolio_id,
            'name': f'Portfolio {portfolio_id}',
            'total_value': 1000000,
            'holdings': [
                {
                    'fund_code': 'HDFC001',
                    'fund_name': 'HDFC Large Cap Fund',
                    'invested_amount': 500000,
                    'current_value': 550000,
                    'returns': 50000,
                    'returns_percentage': 10.0
                },
                {
                    'fund_code': 'SBI002',
                    'fund_name': 'SBI Small Cap Fund',
                    'invested_amount': 300000,
                    'current_value': 360000,
                    'returns': 60000,
                    'returns_percentage': 20.0
                }
            ]
        }
        
        # Generate report
        report = await report_service.generate_portfolio_report(portfolio_data)
        
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/report-templates")
async def get_report_templates():
    """Get available report templates"""
    templates = [
        {
            'id': 'fund_analysis',
            'name': 'Mutual Fund Analysis Report',
            'description': 'Comprehensive fund analysis with AI insights, risk assessment, and investment recommendations',
            'parameters': ['scheme_code'],
            'estimated_time': '2-3 minutes'
        },
        {
            'id': 'market_insights',
            'name': 'Market Insights & Outlook Report',
            'description': 'AI-powered market analysis with sentiment, trends, and investment themes',
            'parameters': [],
            'estimated_time': '3-4 minutes'
        },
        {
            'id': 'portfolio_analysis',
            'name': 'Portfolio Analysis Report',
            'description': 'Complete portfolio review with performance analysis and rebalancing recommendations',
            'parameters': ['portfolio_id'],
            'estimated_time': '4-5 minutes'
        },
        {
            'id': 'risk_assessment',
            'name': 'Risk Assessment Report',
            'description': 'Detailed risk analysis for portfolios and individual funds',
            'parameters': ['portfolio_id', 'scheme_code'],
            'estimated_time': '2-3 minutes'
        },
        {
            'id': 'tax_optimization',
            'name': 'Tax Optimization Report',
            'description': 'Tax planning strategies and capital gains analysis',
            'parameters': ['portfolio_id'],
            'estimated_time': '3-4 minutes'
        }
    ]
    
    return {'templates': templates}

@router.get("/glossary")
async def get_financial_glossary():
    """Get financial terms glossary"""
    return {'glossary': report_service.glossary}

@router.post("/custom-report")
async def generate_custom_report(
    report_config: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """Generate custom report based on configuration"""
    try:
        report_type = report_config.get('type')
        
        if report_type == 'fund_analysis':
            scheme_code = report_config.get('scheme_code')
            if not scheme_code:
                raise HTTPException(status_code=400, detail="scheme_code required for fund analysis")
            
            fund_data = await fund_service.fetch_fund_details(scheme_code)
            nav_history = await fund_service.get_nav_history(scheme_code, 1000)
            analysis_data = {
                'performance_metrics': fund_service.calculate_fund_metrics(nav_history)
            }
            
            return await report_service.generate_fund_report(fund_data, analysis_data)
            
        elif report_type == 'market_insights':
            return await report_service.generate_market_insights_report()
            
        elif report_type == 'portfolio_analysis':
            portfolio_id = report_config.get('portfolio_id')
            if not portfolio_id:
                raise HTTPException(status_code=400, detail="portfolio_id required for portfolio analysis")
            
            # Placeholder portfolio data
            portfolio_data = {
                'id': portfolio_id,
                'name': f'Portfolio {portfolio_id}',
                'total_value': 1000000,
                'holdings': []
            }
            
            return await report_service.generate_portfolio_report(portfolio_data)
            
        else:
            raise HTTPException(status_code=400, detail="Invalid report type")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/report-history")
async def get_report_history(
    limit: int = Query(20, description="Number of reports to fetch"),
    current_user: User = Depends(get_current_user)
):
    """Get user's report generation history"""
    # Placeholder implementation
    # In real implementation, this would fetch from database
    
    from datetime import datetime, timedelta
    import random
    
    reports = []
    for i in range(min(limit, 10)):
        report_types = ['fund_analysis', 'market_insights', 'portfolio_analysis']
        report_type = random.choice(report_types)
        
        reports.append({
            'id': f'report_{i+1}',
            'type': report_type,
            'name': f'{report_type.replace("_", " ").title()} Report',
            'generated_at': (datetime.now() - timedelta(days=i)).isoformat(),
            'status': 'completed',
            'size': f'{random.randint(500, 2000)}KB'
        })
    
    return {
        'reports': reports,
        'total': len(reports)
    }