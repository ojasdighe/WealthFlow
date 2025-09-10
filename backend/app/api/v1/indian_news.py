from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any
from datetime import datetime
import logging

# Import the new Indian market news service
from app.services.indian_news_service import indian_news_service

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/financial-news")
async def get_indian_financial_news(limit: int = Query(10, description="Number of news items to fetch")):
    """Get latest Indian financial news with AI sentiment analysis"""
    try:
        news_data = await indian_news_service.get_indian_financial_news(limit)
        
        return {
            "news": news_data,
            "total": len(news_data),
            "market_focus": "Indian Markets",
            "sources_used": list(indian_news_service.indian_news_sources.keys()),
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching Indian financial news: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch Indian market news: {str(e)}")

@router.get("/market-summary")
async def get_indian_market_summary():
    """Get comprehensive Indian market sentiment summary"""
    try:
        market_summary = await indian_news_service.get_indian_market_summary()
        
        if 'error' in market_summary:
            raise HTTPException(status_code=503, detail=market_summary['error'])
        
        return market_summary
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating Indian market summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate market summary: {str(e)}")

@router.get("/sentiment-analysis")
async def get_indian_sentiment_analysis():
    """Get detailed AI-powered sentiment analysis of Indian markets"""
    try:
        # Get latest Indian news
        news_data = await indian_news_service.get_indian_financial_news(25)
        
        if not news_data:
            raise HTTPException(status_code=503, detail="No Indian market news available")
        
        # Process sentiment analysis data
        sentiment_analysis = {
            "overall_market_sentiment": _calculate_overall_sentiment(news_data),
            "sector_wise_sentiment": _analyze_sector_sentiment(news_data),
            "index_sentiment": _analyze_index_sentiment(news_data),
            "institutional_sentiment": _analyze_institutional_sentiment(news_data),
            "top_positive_news": [item for item in news_data if item.get('sentiment_score', 0) > 0.2][:5],
            "top_negative_news": [item for item in news_data if item.get('sentiment_score', 0) < -0.2][:5],
            "sentiment_distribution": _get_sentiment_distribution(news_data),
            "market_themes": _extract_dominant_themes(news_data),
            "volatility_assessment": _assess_market_volatility(news_data),
            "news_count": len(news_data),
            "analysis_timestamp": datetime.now().isoformat(),
            "ai_model_used": "TextBlob + Indian Market Keywords"
        }
        
        return sentiment_analysis
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in sentiment analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Sentiment analysis failed: {str(e)}")

@router.get("/news-by-category")
async def get_indian_news_by_category(
    category: str = Query(..., description="Indian market category (banking, it, pharma, auto, etc.)")
):
    """Get Indian market news filtered by category"""
    try:
        all_news = await indian_news_service.get_indian_financial_news(50)
        
        # Filter by category
        category_lower = category.lower()
        filtered_news = []
        
        for news in all_news:
            news_category = news.get('category', '').lower()
            news_text = f"{news.get('title', '')} {news.get('summary', '')}".lower()
            
            # Check if category matches
            if (news_category == category_lower or 
                category_lower in news_text or
                any(category_lower in theme.lower() for theme in news.get('themes', []))):
                filtered_news.append(news)
        
        return {
            "news": filtered_news,
            "category": category,
            "total": len(filtered_news),
            "market_focus": "Indian Markets",
            "available_categories": _get_available_categories(),
        }
        
    except Exception as e:
        logger.error(f"Error filtering news by category: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Category filtering failed: {str(e)}")

@router.get("/trending-themes")
async def get_indian_trending_themes():
    """Get trending themes from Indian financial news"""
    try:
        news_data = await indian_news_service.get_indian_financial_news(40)
        
        if not news_data:
            raise HTTPException(status_code=503, detail="No Indian market news available")
        
        # Extract and count all themes
        all_themes = []
        theme_details = {}
        
        for news in news_data:
            themes = news.get('themes', [])
            for theme in themes:
                all_themes.append(theme)
                
                if theme not in theme_details:
                    theme_details[theme] = {
                        'count': 0,
                        'sentiment_scores': [],
                        'related_companies': set(),
                        'sectors': set()
                    }
                
                theme_details[theme]['count'] += 1
                theme_details[theme]['sentiment_scores'].append(news.get('sentiment_score', 0))
                theme_details[theme]['related_companies'].update(news.get('indian_companies', []))
                theme_details[theme]['sectors'].update(news.get('sector_impact', []))
        
        # Sort themes by frequency and calculate sentiment
        trending_themes = []
        for theme, details in theme_details.items():
            if details['count'] >= 2:  # Only themes mentioned multiple times
                avg_sentiment = sum(details['sentiment_scores']) / len(details['sentiment_scores'])
                
                trending_themes.append({
                    "theme": theme,
                    "mention_count": details['count'],
                    "average_sentiment": round(avg_sentiment, 3),
                    "sentiment_label": _get_sentiment_label(avg_sentiment),
                    "related_companies": list(details['related_companies'])[:5],
                    "affected_sectors": list(details['sectors'])[:3],
                    "trend_strength": "High" if details['count'] >= 5 else "Medium" if details['count'] >= 3 else "Low"
                })
        
        # Sort by mention count and sentiment strength
        trending_themes.sort(key=lambda x: (x['mention_count'], abs(x['average_sentiment'])), reverse=True)
        
        return {
            "trending_themes": trending_themes[:12],
            "analysis_period": "Last 48 hours",
            "total_news_analyzed": len(news_data),
            "market_focus": "Indian Markets",
            "generated_at": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extracting trending themes: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Theme analysis failed: {str(e)}")

@router.get("/sector-sentiment")
async def get_indian_sector_sentiment():
    """Get AI-powered sentiment analysis by Indian market sectors"""
    try:
        news_data = await indian_news_service.get_indian_financial_news(35)
        
        if not news_data:
            raise HTTPException(status_code=503, detail="No Indian market news available")
        
        # Get sector sentiment from the news service
        market_summary = await indian_news_service.get_indian_market_summary()
        sector_sentiments = market_summary.get('sector_sentiments', {})
        
        # Enhance with additional analysis
        enhanced_sector_data = {}
        
        for sector, data in sector_sentiments.items():
            # Find news items related to this sector
            sector_news = []
            sector_keywords = _get_sector_keywords(sector)
            
            for news in news_data:
                news_text = f"{news.get('title', '')} {news.get('summary', '')}".lower()
                if any(keyword in news_text for keyword in sector_keywords):
                    sector_news.append(news)
            
            enhanced_sector_data[sector] = {
                **data,
                "recent_news": len(sector_news),
                "key_companies": _extract_sector_companies(sector_news, sector),
                "market_impact": _assess_sector_market_impact(sector_news),
                "volatility": _assess_sector_volatility(sector_news),
                "investment_outlook": _get_investment_outlook(data['average_sentiment'])
            }
        
        return {
            "sector_sentiment": enhanced_sector_data,
            "analysis_timestamp": datetime.now().isoformat(),
            "total_sectors_analyzed": len(enhanced_sector_data),
            "market_focus": "Indian Markets",
            "methodology": "AI-powered sentiment analysis with Indian market context"
        }
        
    except Exception as e:
        logger.error(f"Error in sector sentiment analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Sector analysis failed: {str(e)}")

@router.get("/index-sentiment")
async def get_indian_index_sentiment():
    """Get sentiment analysis for major Indian indices"""
    try:
        news_data = await indian_news_service.get_indian_financial_news(30)
        
        if not news_data:
            raise HTTPException(status_code=503, detail="No Indian market news available")
        
        # Get index sentiment from market summary
        market_summary = await indian_news_service.get_indian_market_summary()
        index_sentiments = market_summary.get('index_sentiments', {})
        
        # Enhance with technical and news analysis
        enhanced_index_data = {}
        
        for index_name, data in index_sentiments.items():
            enhanced_index_data[index_name] = {
                **data,
                "index_full_name": _get_index_full_name(index_name),
                "current_trend": _determine_index_trend(data['sentiment']),
                "news_impact": "High" if data['mentions'] >= 5 else "Medium" if data['mentions'] >= 2 else "Low",
                "trading_recommendation": _get_trading_recommendation(data['sentiment']),
                "risk_level": _assess_index_risk(data['sentiment'], data['mentions'])
            }
        
        return {
            "index_sentiment": enhanced_index_data,
            "market_overview": {
                "overall_market_sentiment": market_summary.get('sentiment_label', 'Neutral'),
                "market_mood": market_summary.get('market_mood', 'Mixed'),
                "volatility_outlook": market_summary.get('volatility_outlook', 'Moderate')
            },
            "analysis_timestamp": datetime.now().isoformat(),
            "indices_analyzed": list(enhanced_index_data.keys()),
            "market_focus": "Indian Stock Indices"
        }
        
    except Exception as e:
        logger.error(f"Error in index sentiment analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Index analysis failed: {str(e)}")

# Helper functions - Fixed duplicates and missing functions

def _calculate_overall_sentiment(news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate overall market sentiment"""
    scores = [item.get('sentiment_score', 0) for item in news_data]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    return {
        "average_sentiment": round(avg_score, 3),
        "sentiment_label": _get_sentiment_label(avg_score),
        "confidence": min(abs(avg_score) + 0.3, 1.0),
        "total_articles": len(news_data)
    }

def _analyze_sector_sentiment(news_data: List[Dict[str, Any]]) -> Dict[str, Dict]:
    """Analyze sentiment by sectors"""
    sectors = {}
    
    for news in news_data:
        for sector in news.get('sector_impact', []):
            if sector not in sectors:
                sectors[sector] = []
            sectors[sector].append(news.get('sentiment_score', 0))
    
    sector_analysis = {}
    for sector, scores in sectors.items():
        avg_sentiment = sum(scores) / len(scores)
        sector_analysis[sector] = {
            "average_sentiment": round(avg_sentiment, 3),
            "sentiment_label": _get_sentiment_label(avg_sentiment),
            "news_count": len(scores)
        }
    
    return sector_analysis

def _analyze_index_sentiment(news_data: List[Dict[str, Any]]) -> Dict[str, Dict]:
    """Analyze sentiment for major indices"""
    index_scores = {'sensex': [], 'nifty': [], 'general': []}
    
    for news in news_data:
        text = f"{news.get('title', '')} {news.get('summary', '')}".lower()
        score = news.get('sentiment_score', 0)
        
        if 'sensex' in text:
            index_scores['sensex'].append(score)
        elif 'nifty' in text:
            index_scores['nifty'].append(score)
        else:
            index_scores['general'].append(score)
    
    analysis = {}
    for index, scores in index_scores.items():
        if scores:
            avg_sentiment = sum(scores) / len(scores)
            analysis[index] = {
                "sentiment": round(avg_sentiment, 3),
                "label": _get_sentiment_label(avg_sentiment),
                "mentions": len(scores)
            }
    
    return analysis

def _analyze_institutional_sentiment(news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze FII/DII sentiment"""
    fii_scores = []
    dii_scores = []
    
    for news in news_data:
        text = f"{news.get('title', '')} {news.get('summary', '')}".lower()
        score = news.get('sentiment_score', 0)
        
        # FII keywords
        if any(word in text for word in ['fii', 'foreign institutional', 'foreign investor', 'overseas', 'global funds']):
            fii_scores.append(score)
        
        # DII keywords  
        if any(word in text for word in ['dii', 'domestic institutional', 'mutual fund', 'insurance', 'pension fund']):
            dii_scores.append(score)
    
    institutional_analysis = {}
    
    # FII analysis
    if fii_scores:
        avg_fii = sum(fii_scores) / len(fii_scores)
        institutional_analysis['fii'] = {
            'average_sentiment': round(avg_fii, 3),
            'sentiment_label': _get_sentiment_label(avg_fii),
            'activity_level': 'High' if len(fii_scores) >= 3 else 'Medium' if len(fii_scores) >= 2 else 'Low',
            'flow_direction': 'Inflow' if avg_fii > 0.1 else 'Outflow' if avg_fii < -0.1 else 'Mixed',
            'mentions': len(fii_scores)
        }
    
    # DII analysis
    if dii_scores:
        avg_dii = sum(dii_scores) / len(dii_scores)
        institutional_analysis['dii'] = {
            'average_sentiment': round(avg_dii, 3),
            'sentiment_label': _get_sentiment_label(avg_dii),
            'activity_level': 'High' if len(dii_scores) >= 3 else 'Medium' if len(dii_scores) >= 2 else 'Low',
            'flow_direction': 'Buying' if avg_dii > 0.1 else 'Selling' if avg_dii < -0.1 else 'Mixed',
            'mentions': len(dii_scores)
        }
    
    # Overall institutional sentiment
    all_scores = fii_scores + dii_scores
    if all_scores:
        overall_sentiment = sum(all_scores) / len(all_scores)
        institutional_analysis['overall'] = {
            'sentiment': round(overall_sentiment, 3),
            'label': _get_sentiment_label(overall_sentiment),
            'market_impact': 'High' if abs(overall_sentiment) > 0.3 else 'Medium' if abs(overall_sentiment) > 0.1 else 'Low'
        }
    
    return institutional_analysis

def _get_sentiment_distribution(news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Get sentiment distribution statistics"""
    scores = [item.get('sentiment_score', 0) for item in news_data]
    
    positive_count = sum(1 for score in scores if score > 0.1)
    negative_count = sum(1 for score in scores if score < -0.1)
    neutral_count = len(scores) - positive_count - negative_count
    
    return {
        'positive': {
            'count': positive_count,
            'percentage': round((positive_count / len(scores)) * 100, 1) if scores else 0
        },
        'negative': {
            'count': negative_count,
            'percentage': round((negative_count / len(scores)) * 100, 1) if scores else 0
        },
        'neutral': {
            'count': neutral_count,
            'percentage': round((neutral_count / len(scores)) * 100, 1) if scores else 0
        },
        'total_analyzed': len(scores),
        'average_score': round(sum(scores) / len(scores), 3) if scores else 0
    }

def _extract_dominant_themes(news_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Extract and rank dominant market themes"""
    theme_analysis = {}
    
    for news in news_data:
        themes = news.get('themes', [])
        sentiment_score = news.get('sentiment_score', 0)
        
        for theme in themes:
            if theme not in theme_analysis:
                theme_analysis[theme] = {
                    'count': 0,
                    'sentiment_scores': [],
                    'news_titles': [],
                    'impact_level': 0
                }
            
            theme_analysis[theme]['count'] += 1
            theme_analysis[theme]['sentiment_scores'].append(sentiment_score)
            theme_analysis[theme]['news_titles'].append(news.get('title', '')[:100])
            
            # Add impact based on market_impact
            impact = news.get('market_impact', 'Low')
            if impact == 'High':
                theme_analysis[theme]['impact_level'] += 3
            elif impact == 'Medium':
                theme_analysis[theme]['impact_level'] += 2
            else:
                theme_analysis[theme]['impact_level'] += 1
    
    # Process and rank themes
    dominant_themes = []
    for theme, data in theme_analysis.items():
        if data['count'] >= 2:  # Only themes mentioned multiple times
            avg_sentiment = sum(data['sentiment_scores']) / len(data['sentiment_scores'])
            dominance_score = data['count'] * (1 + abs(avg_sentiment)) + (data['impact_level'] / 10)
            
            dominant_themes.append({
                'theme': theme,
                'mention_count': data['count'],
                'average_sentiment': round(avg_sentiment, 3),
                'sentiment_label': _get_sentiment_label(avg_sentiment),
                'dominance_score': round(dominance_score, 2),
                'impact_level': 'High' if data['impact_level'] >= 8 else 'Medium' if data['impact_level'] >= 4 else 'Low',
                'sample_headlines': data['news_titles'][:2]
            })
    
    # Sort by dominance score
    dominant_themes.sort(key=lambda x: x['dominance_score'], reverse=True)
    return dominant_themes[:8]

def _assess_market_volatility(news_data: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Assess overall market volatility based on news"""
    volatility_indicators = []
    sentiment_variance = []
    
    for news in news_data:
        # Collect volatility indicators
        vol_indicator = news.get('volatility_indicator', 'Stable')
        volatility_indicators.append(vol_indicator)
        
        # Collect sentiment scores for variance calculation
        sentiment_variance.append(news.get('sentiment_score', 0))
        
        # Check for volatility keywords in content
        text = f"{news.get('title', '')} {news.get('summary', '')}".lower()
        high_vol_keywords = ['volatile', 'uncertainty', 'swing', 'fluctuation', 'crash', 'rally', 'surge', 'plunge']
        
        if any(keyword in text for keyword in high_vol_keywords):
            volatility_indicators.append('High')
    
    # Calculate volatility metrics
    high_vol_count = volatility_indicators.count('High')
    moderate_vol_count = volatility_indicators.count('Moderate') + volatility_indicators.count('Medium')
    stable_count = volatility_indicators.count('Stable') + volatility_indicators.count('Low')
    
    total_indicators = len(volatility_indicators)
    
    # Calculate sentiment variance (measure of sentiment dispersion)
    if len(sentiment_variance) > 1:
        mean_sentiment = sum(sentiment_variance) / len(sentiment_variance)
        variance = sum((x - mean_sentiment) ** 2 for x in sentiment_variance) / len(sentiment_variance)
        std_deviation = variance ** 0.5
    else:
        std_deviation = 0
    
    # Determine overall volatility
    if high_vol_count > total_indicators * 0.4 or std_deviation > 0.5:
        overall_volatility = 'High'
        volatility_score = min(high_vol_count / total_indicators + std_deviation, 1.0)
    elif moderate_vol_count > total_indicators * 0.3 or std_deviation > 0.25:
        overall_volatility = 'Moderate'
        volatility_score = min(moderate_vol_count / total_indicators + (std_deviation * 0.5), 1.0)
    else:
        overall_volatility = 'Low'
        volatility_score = max(stable_count / total_indicators - std_deviation, 0.0)
    
    return {
        'overall_assessment': overall_volatility,
        'volatility_score': round(volatility_score, 3),
        'sentiment_deviation': round(std_deviation, 3),
        'indicators': {
            'high': high_vol_count,
            'moderate': moderate_vol_count,
            'stable': stable_count
        },
        'market_stress_level': 'High' if std_deviation > 0.6 else 'Medium' if std_deviation > 0.3 else 'Low',
        'prediction': _predict_volatility_trend(volatility_indicators[-5:]) if len(volatility_indicators) >= 5 else 'Stable'
    }

def _get_available_categories() -> List[str]:
    """Get list of available Indian market categories"""
    return [
        'indices', 'banking', 'it_sector', 'auto_sector', 'telecom',
        'pharma', 'fmcg', 'energy', 'metals', 'policy', 'ipo',
        'earnings', 'global_impact', 'currency', 'agriculture',
        'real_estate', 'infrastructure', 'textiles'
    ]

def _get_sentiment_label(score: float) -> str:
    """Convert sentiment score to label"""
    if score > 0.3:
        return 'Very Positive'
    elif score > 0.1:
        return 'Positive' 
    elif score > -0.1:
        return 'Neutral'
    elif score > -0.3:
        return 'Negative'
    else:
        return 'Very Negative'

def _get_sector_keywords(sector: str) -> List[str]:
    """Get keywords for specific sectors"""
    sector_keywords = {
        'Banking': ['bank', 'banking', 'sbi', 'hdfc', 'icici', 'axis', 'kotak', 'rbi', 'credit', 'loan', 'deposit'],
        'IT': ['it', 'software', 'technology', 'tcs', 'infosys', 'wipro', 'tech mahindra', 'hcl', 'digital'],
        'Pharma': ['pharma', 'pharmaceutical', 'drug', 'medicine', 'healthcare', 'sun pharma', 'dr reddy', 'cipla'],
        'Auto': ['auto', 'automobile', 'car', 'vehicle', 'maruti', 'tata motors', 'bajaj auto', 'hero motocorp'],
        'FMCG': ['fmcg', 'consumer goods', 'hindustan unilever', 'itc', 'nestle', 'britannia', 'rural'],
        'Energy': ['energy', 'power', 'oil', 'gas', 'reliance', 'ongc', 'ntpc', 'coal india', 'renewable'],
        'Metals': ['metal', 'steel', 'mining', 'tata steel', 'hindalco', 'vedanta', 'aluminum', 'copper'],
        'Telecom': ['telecom', 'mobile', 'bharti airtel', 'reliance jio', 'vodafone idea', 'broadband']
    }
    return sector_keywords.get(sector, [sector.lower()])

def _extract_sector_companies(sector_news: List[Dict[str, Any]], sector: str) -> List[str]:
    """Extract companies mentioned in sector news"""
    companies = set()
    
    sector_company_map = {
        'Banking': ['SBI', 'HDFC Bank', 'ICICI Bank', 'Axis Bank', 'Kotak Mahindra', 'IndusInd Bank'],
        'IT': ['TCS', 'Infosys', 'Wipro', 'Tech Mahindra', 'HCL Technologies', 'Mindtree'],
        'Pharma': ['Sun Pharma', 'Dr Reddy', 'Cipla', 'Lupin', 'Biocon', 'Aurobindo Pharma'],
        'Auto': ['Maruti Suzuki', 'Tata Motors', 'Bajaj Auto', 'Hero MotoCorp', 'Mahindra', 'Eicher Motors'],
        'FMCG': ['Hindustan Unilever', 'ITC', 'Nestle India', 'Britannia', 'Dabur', 'Marico'],
        'Energy': ['Reliance Industries', 'ONGC', 'NTPC', 'Power Grid', 'Coal India', 'IOC'],
        'Metals': ['Tata Steel', 'Hindalco', 'Vedanta', 'JSW Steel', 'NMDC', 'SAIL'],
        'Telecom': ['Bharti Airtel', 'Reliance Jio', 'Vodafone Idea', 'Tata Communications']
    }
    
    sector_companies = sector_company_map.get(sector, [])
    
    for news in sector_news:
        mentioned_companies = news.get('indian_companies', [])
        for company in mentioned_companies:
            if company in sector_companies:
                companies.add(company)
    
    return list(companies)[:5]

def _assess_sector_market_impact(sector_news: List[Dict[str, Any]]) -> str:
    """Assess market impact of sector news"""
    if not sector_news:
        return 'Low'
    
    high_impact_count = sum(1 for news in sector_news if news.get('market_impact', 'Low') == 'High')
    medium_impact_count = sum(1 for news in sector_news if news.get('market_impact', 'Low') == 'Medium')
    
    total_news = len(sector_news)
    
    if high_impact_count > total_news * 0.4:
        return 'High'
    elif high_impact_count + medium_impact_count > total_news * 0.5:
        return 'Medium'
    else:
        return 'Low'

def _assess_sector_volatility(sector_news: List[Dict[str, Any]]) -> str:
    """Assess volatility in specific sector"""
    if not sector_news:
        return 'Stable'
    
    sentiment_scores = [news.get('sentiment_score', 0) for news in sector_news]
    
    # Calculate sentiment variance
    if len(sentiment_scores) > 1:
        mean_sentiment = sum(sentiment_scores) / len(sentiment_scores)
        variance = sum((x - mean_sentiment) ** 2 for x in sentiment_scores) / len(sentiment_scores)
        
        if variance > 0.25:
            return 'High'
        elif variance > 0.1:
            return 'Moderate'
    
    return 'Stable'

def _get_investment_outlook(sentiment: float) -> str:
    """Get investment outlook based on sentiment"""
    if sentiment > 0.3:
        return 'Strong Buy'
    elif sentiment > 0.1:
        return 'Buy'
    elif sentiment > -0.1:
        return 'Hold'
    elif sentiment > -0.3:
        return 'Sell'
    else:
        return 'Strong Sell'

def _get_index_full_name(index_name: str) -> str:
    """Get full name of Indian indices"""
    index_names = {
        'sensex': 'BSE Sensex',
        'nifty': 'NSE Nifty 50',
        'bank_nifty': 'Nifty Bank',
        'it_index': 'Nifty IT',
        'general': 'General Market'
    }
    return index_names.get(index_name, index_name.upper())

def _determine_index_trend(sentiment: float) -> str:
    """Determine trend direction for indices"""
    if sentiment > 0.2:
        return 'Strong Uptrend'
    elif sentiment > 0.05:
        return 'Uptrend'
    elif sentiment < -0.2:
        return 'Strong Downtrend'
    elif sentiment < -0.05:
        return 'Downtrend'
    else:
        return 'Sideways'

def _get_trading_recommendation(sentiment: float) -> str:
    """Get trading recommendation based on sentiment"""
    if sentiment > 0.25:
        return 'Strong Buy'
    elif sentiment > 0.1:
        return 'Buy'
    elif sentiment > -0.1:
        return 'Hold'
    elif sentiment > -0.25:
        return 'Sell'
    else:
        return 'Strong Sell'

def _assess_index_risk(sentiment: float, mentions: int) -> str:
    """Assess risk level for indices"""
    # Higher mentions with extreme sentiment = higher risk
    risk_score = abs(sentiment) * (mentions / 10)
    
    if risk_score > 0.5 or abs(sentiment) > 0.4:
        return 'High Risk'
    elif risk_score > 0.25 or abs(sentiment) > 0.2:
        return 'Medium Risk'
    else:
        return 'Low Risk'

def _predict_volatility_trend(recent_indicators: List[str]) -> str:
    """Predict volatility trend based on recent indicators"""
    high_count = recent_indicators.count('High')
    moderate_count = recent_indicators.count('Moderate') + recent_indicators.count('Medium')
    
    if high_count >= 3:
        return 'Increasing'
    elif high_count == 0 and moderate_count <= 1:
        return 'Decreasing'
    else:
        return 'Stable'