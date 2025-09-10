import httpx
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.fund import MutualFund, NavHistory, FundAnalysis
from app.core.config import settings
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
import json

class FundService:
    def __init__(self):
        self.base_url = "https://api.mfapi.in/mf"
        
    async def fetch_all_funds(self) -> List[Dict[str, Any]]:
        """Fetch all mutual funds from MFAPI"""
        async with httpx.AsyncClient() as client:
            response = await client.get(self.base_url)
            if response.status_code == 200:
                return response.json()
            return []
    
    async def fetch_fund_details(self, scheme_code: str) -> Dict[str, Any]:
        """Fetch detailed fund information"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.base_url}/{scheme_code}")
            if response.status_code == 200:
                return response.json()
            return {}
    
    async def search_funds(self, query: str, category: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Search funds with filters"""
        all_funds = await self.fetch_all_funds()
        
        # Filter by query
        if query:
            query_lower = query.lower()
            all_funds = [
                fund for fund in all_funds 
                if query_lower in fund.get('schemeName', '').lower()
            ]
        
        # Filter by category
        if category:
            all_funds = [
                fund for fund in all_funds 
                if category.lower() in fund.get('schemeName', '').lower()
            ]
        
        return all_funds[:limit]
    
    async def get_nav_history(self, scheme_code: str, days: int = 365) -> List[Dict[str, Any]]:
        """Get NAV history for a fund"""
        fund_data = await self.fetch_fund_details(scheme_code)
        nav_data = fund_data.get('data', [])
        
        # Limit to requested days
        if days and len(nav_data) > days:
            nav_data = nav_data[:days]
            
        return nav_data
    
    def predict_nav(self, nav_history: List[Dict[str, Any]], days_ahead: int = 30) -> Dict[str, Any]:
        """Predict future NAV using multiple models"""
        if len(nav_history) < 30:
            return {"error": "Insufficient data for prediction"}
        
        # Prepare data
        df = pd.DataFrame(nav_history)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df['nav'] = pd.to_numeric(df['nav'])
        
        # Feature engineering
        df['day_of_year'] = df['date'].dt.dayofyear
        df['month'] = df['date'].dt.month
        df['nav_lag1'] = df['nav'].shift(1)
        df['nav_lag7'] = df['nav'].shift(7)
        df['nav_ma7'] = df['nav'].rolling(7).mean()
        df['nav_ma30'] = df['nav'].rolling(30).mean()
        
        # Remove NaN values
        df = df.dropna()
        
        if len(df) < 20:
            return {"error": "Insufficient clean data for prediction"}
        
        # Prepare features and target
        features = ['day_of_year', 'month', 'nav_lag1', 'nav_lag7', 'nav_ma7', 'nav_ma30']
        X = df[features].values
        y = df['nav'].values
        
        # Split data
        train_size = int(len(X) * 0.8)
        X_train, X_test = X[:train_size], X[train_size:]
        y_train, y_test = y[:train_size], y[train_size:]
        
        # Train models
        models = {
            'linear_regression': LinearRegression(),
            'random_forest': RandomForestRegressor(n_estimators=100, random_state=42)
        }
        
        predictions = {}
        accuracies = {}
        
        for name, model in models.items():
            model.fit(X_train, y_train)
            
            # Test accuracy
            test_pred = model.predict(X_test)
            mse = np.mean((y_test - test_pred) ** 2)
            rmse = np.sqrt(mse)
            accuracies[name] = {'rmse': rmse, 'mse': mse}
            
            # Future predictions
            last_row = X[-1:].copy()
            future_predictions = []
            
            for _ in range(days_ahead):
                pred = model.predict(last_row)[0]
                future_predictions.append(pred)
                
                # Update features for next prediction
                last_row[0][2] = pred  # nav_lag1
                if len(future_predictions) >= 7:
                    last_row[0][3] = future_predictions[-7]  # nav_lag7
                
            predictions[name] = future_predictions
        
        # Ensemble prediction (average of models)
        ensemble_pred = np.mean([predictions[name] for name in predictions], axis=0)
        
        # Calculate confidence intervals (simple approach)
        std_dev = np.std([predictions[name] for name in predictions], axis=0)
        confidence_lower = ensemble_pred - 1.96 * std_dev
        confidence_upper = ensemble_pred + 1.96 * std_dev
        
        return {
            'predictions': {
                'ensemble': ensemble_pred.tolist(),
                'individual_models': {name: pred for name, pred in predictions.items()},
                'confidence_interval': {
                    'lower': confidence_lower.tolist(),
                    'upper': confidence_upper.tolist()
                }
            },
            'accuracy_metrics': accuracies,
            'prediction_dates': [
                (datetime.now() + timedelta(days=i+1)).strftime('%Y-%m-%d') 
                for i in range(days_ahead)
            ]
        }
    
    async def analyze_fund_sentiment(self, fund_name: str) -> Dict[str, Any]:
        """Analyze fund sentiment (placeholder for AI integration)"""
        # This would integrate with OpenAI/Claude for sentiment analysis
        return {
            'sentiment_score': 0.7,
            'sentiment_label': 'Positive',
            'key_factors': [
                'Strong performance in technology sector',
                'Experienced fund manager',
                'Low expense ratio'
            ],
            'risk_factors': [
                'High volatility in small-cap segment',
                'Market concentration risk'
            ]
        }
    
    def calculate_fund_metrics(self, nav_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate various fund performance metrics"""
        if len(nav_history) < 30:
            return {}
        
        df = pd.DataFrame(nav_history)
        df['nav'] = pd.to_numeric(df['nav'])
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Calculate returns
        df['daily_return'] = df['nav'].pct_change()
        
        # Performance metrics
        current_nav = df['nav'].iloc[-1]
        nav_1y_ago = df['nav'].iloc[-252] if len(df) >= 252 else df['nav'].iloc[0]
        nav_3y_ago = df['nav'].iloc[-756] if len(df) >= 756 else df['nav'].iloc[0]
        
        returns_1y = ((current_nav - nav_1y_ago) / nav_1y_ago) * 100
        returns_3y = ((current_nav - nav_3y_ago) / nav_3y_ago) * 100
        
        # Risk metrics
        volatility = df['daily_return'].std() * np.sqrt(252) * 100
        max_drawdown = ((df['nav'] / df['nav'].expanding().max()) - 1).min() * 100
        
        # Sharpe ratio (assuming risk-free rate of 6%)
        excess_returns = df['daily_return'].mean() * 252 - 0.06
        sharpe_ratio = excess_returns / (df['daily_return'].std() * np.sqrt(252))
        
        return {
            'returns_1y': round(returns_1y, 2),
            'returns_3y': round(returns_3y, 2),
            'volatility': round(volatility, 2),
            'max_drawdown': round(max_drawdown, 2),
            'sharpe_ratio': round(sharpe_ratio, 2),
            'current_nav': round(current_nav, 2)
        }

fund_service = FundService()