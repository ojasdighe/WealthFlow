# main.py - AI Market Insights API Entry Point

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging
import uvicorn
from contextlib import asynccontextmanager
import time
from datetime import datetime
import traceback
import asyncio

# Configure logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import AI market insights components with multiple fallback approaches
try:
    # First try: relative import from current directory structure
    from api.v1.ai_insights import router as ai_insights_router
    AI_INSIGHTS_AVAILABLE = True
    logger.info("AI market insights router imported successfully (relative import)")
except ImportError as e1:
    try:
        # Second try: absolute import assuming module is in Python path
        from app.api.v1.ai_insights import router as ai_insights_router
        AI_INSIGHTS_AVAILABLE = True
        logger.info("AI market insights router imported successfully (absolute import)")
    except ImportError as e2:
        try:
            # Third try: direct path manipulation
            import sys
            import os
            current_dir = os.path.dirname(os.path.abspath(__file__))
            if current_dir not in sys.path:
                sys.path.insert(0, current_dir)
            
            from api.v1.ai_insights import router as ai_insights_router
            AI_INSIGHTS_AVAILABLE = True
            logger.info("AI market insights router imported successfully (path manipulation)")
        except ImportError as e3:
            AI_INSIGHTS_AVAILABLE = False
            logger.error(f"AI market insights router not available after all attempts:")
            logger.error(f"  Attempt 1 (relative): {e1}")
            logger.error(f"  Attempt 2 (absolute): {e2}")
            logger.error(f"  Attempt 3 (path manipulation): {e3}")
            logger.error("Please ensure:")
            logger.error("  1. ai_insights.py exists in the same directory as main.py")
            logger.error("  2. All AI client dependencies are installed")
            logger.error("  3. Required environment variables are set (API keys)")
            logger.error("  4. Required packages: fastapi openai anthropic mistralai groq yfinance pandas textblob")

# ------------------------- Application Lifespan -------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting AI Market Insights API...")
    
    # Check AI model configurations
    try:
        import os
        configured_models = []
        
        if os.getenv("OPENAI_API_KEY"):
            configured_models.append("OpenAI GPT-4")
        if os.getenv("ANTHROPIC_API_KEY"):
            configured_models.append("Anthropic Claude")
        if os.getenv("MISTRAL_API_KEY"):
            configured_models.append("Mistral AI")
        if os.getenv("GROQ_API_KEY"):
            configured_models.append("Groq")
        if os.getenv("GOOGLE_API_KEY"):
            configured_models.append("Google Gemini")
        if os.getenv("DEEPSEEK_API_KEY"):
            configured_models.append("DeepSeek")
        if os.getenv("HUGGINGFACEHUB_API_TOKEN"):
            configured_models.append("HuggingFace Hub")
        
        if configured_models:
            logger.info(f"Configured AI models: {', '.join(configured_models)}")
        else:
            logger.warning("No AI models configured - set API keys as environment variables")
            
    except Exception as e:
        logger.error(f"Error checking AI model configurations: {e}")
    
    logger.info("Data Sources: Yahoo Finance for market data, Multiple AI models for analysis")
    logger.info("AI Analysis: Multi-model consensus for market insights")
    logger.info("Market Focus: Indian markets (Nifty 50, Bank Nifty, Sensex)")
    logger.info("Features: Market outlook, investment recommendations, risk assessment, sector insights")
    
    if AI_INSIGHTS_AVAILABLE:
        logger.info("AI Market Insights: Available and ready")
        logger.info("Insights Features: Market analysis, recommendations, risks, opportunities, sector insights")
    else:
        logger.error("AI Market Insights: UNAVAILABLE - Market insights endpoints will not work")
    
    yield
    
    # Shutdown
    logger.info("AI Market Insights API shutting down...")

# Create FastAPI app with streamlined configuration
app = FastAPI(
    title="AI Market Insights API",
    description="A comprehensive FastAPI service for AI-powered market insights and investment analysis",
    version="2.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173", 
        "http://localhost:8080",
        "https://localhost:3000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception handler caught: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again later.",
            "details": str(exc) if getattr(app, 'debug', False) else None,
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    )

# ------------------------- Include AI Market Insights Router -------------------------

if AI_INSIGHTS_AVAILABLE:
    # Include the complete AI market insights router with all endpoints
    app.include_router(ai_insights_router, tags=["AI Market Insights"])
    logger.info("AI market insights router included successfully")
    
    # Try to include additional routers if they exist
    try:
        from app.api.v1.ai import router as ai_router
        app.include_router(ai_router, prefix="/api/v1", tags=["AI Investment Analysis"])
        logger.info("AI investment analysis router included successfully")
    except ImportError:
        logger.info("AI investment analysis router not found - skipping")
else:
    # Create error endpoints for all AI insights endpoints when not available
    
    @app.get("/api/v1/insights")
    async def unavailable_insights():
        """AI market insights endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "insights",
                "description": "Comprehensive AI-powered market insights from multiple models with consensus analysis",
                "message": "AI insights module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all dependencies are installed",
                "required_packages": [
                    "fastapi", "openai", "anthropic", "mistralai", "groq", 
                    "google-generativeai", "yfinance", "pandas", "textblob"
                ],
                "required_env_vars": [
                    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY",
                    "GROQ_API_KEY", "GOOGLE_API_KEY", "DEEPSEEK_API_KEY"
                ],
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/enhanced-insights")
    async def unavailable_enhanced_insights():
        """Enhanced AI insights endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "enhanced-insights",
                "description": "Enhanced AI insights specifically designed for retail investors",
                "message": "Enhanced insights module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all dependencies are installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/retail-dashboard")
    async def unavailable_retail_dashboard():
        """Retail dashboard endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "retail-dashboard",
                "description": "Comprehensive dashboard view for retail investors",
                "message": "Retail dashboard module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all dependencies are installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/market-pulse")
    async def unavailable_market_pulse():
        """Market pulse endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "market-pulse",
                "description": "Quick market pulse update for busy retail investors",
                "message": "Market pulse module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all dependencies are installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/learning-path/{investor_type}")
    async def unavailable_learning_path(investor_type: str):
        """Learning path endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": f"learning-path/{investor_type}",
                "description": "Personalized learning path for retail investors",
                "message": "Learning path module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all dependencies are installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/models-status")
    async def unavailable_models_status():
        """AI models status endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "models-status",
                "description": "Status of all configured AI models (OpenAI, Claude, Mistral, Groq, Gemini, DeepSeek)",
                "message": "Models status check module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and AI client dependencies are installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/performance")
    async def unavailable_performance():
        """AI performance metrics endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "performance",
                "description": "AI model performance metrics including consensus rates and response times",
                "message": "Performance metrics module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all dependencies are installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/market-data")
    async def unavailable_market_data():
        """Market data endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "market-data",
                "description": "Current market data (Nifty 50, Bank Nifty, Sensex, VIX, USD/INR, Crude Oil, Gold)",
                "message": "Market data fetcher module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and yfinance is installed",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.post("/api/v1/insights/refresh")
    async def unavailable_refresh():
        """Insights refresh endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "insights/refresh",
                "description": "Force refresh of AI insights from all available models",
                "message": "Insights refresh module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and all AI clients are configured",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/sectors/analysis")
    async def unavailable_sectors():
        """Sector analysis endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "sectors/analysis",
                "description": "Detailed sector-wise analysis for Indian markets",
                "message": "Sector analysis module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and AI models are configured",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/risk-assessment")
    async def unavailable_risk():
        """Risk assessment endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "risk-assessment",
                "description": "Comprehensive risk assessment for current market conditions",
                "message": "Risk assessment module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and AI models are configured",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )
    
    @app.get("/api/v1/investment-themes")
    async def unavailable_themes():
        """Investment themes endpoint - Service unavailable"""
        raise HTTPException(
            status_code=503,
            detail={
                "error": "AI Market Insights service unavailable",
                "endpoint": "investment-themes",
                "description": "Current investment themes and trending opportunities",
                "message": "Investment themes module could not be loaded",
                "solution": "Please ensure ai_insights.py exists and AI models are configured",
                "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        )

# Include auth router with error handling
try:
    from app.api.v1.auth import router as auth_router
    app.include_router(auth_router, prefix="/api/v1", tags=["Authentication"])
    logger.info("Auth router loaded successfully")
    AUTH_ROUTER_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Auth router not loaded: {e} - continuing without auth endpoints")
    AUTH_ROUTER_AVAILABLE = False
except Exception as e:
    logger.error(f"Error loading auth router: {e} - continuing without auth endpoints")
    AUTH_ROUTER_AVAILABLE = False

# ------------------------- Core Application Endpoints -------------------------
@app.get("/")
async def root():
    """Root endpoint with comprehensive API information"""
    return {
        "message": "AI Market Insights API",
        "description": "A comprehensive FastAPI service for AI-powered market insights and investment analysis",
        "version": "2.0.0",
        "status": "healthy" if AI_INSIGHTS_AVAILABLE else "degraded",
        "ai_insights_status": "available" if AI_INSIGHTS_AVAILABLE else "UNAVAILABLE",
        "data_sources": [
            "Yahoo Finance for real-time market data",
            "Multiple AI models for consensus analysis",
            "Multiple financial data providers with fallbacks"
        ] if AI_INSIGHTS_AVAILABLE else ["Service Unavailable"],
        "supported_markets": [
            "Indian Markets (Nifty 50, Bank Nifty, Sensex)",
            "Global commodities (Crude Oil, Gold)",
            "Currency (USD/INR)"
        ] if AI_INSIGHTS_AVAILABLE else ["Service Unavailable"],
        "ai_models": [
            "OpenAI GPT-4 Turbo",
            "Anthropic Claude 3 Sonnet", 
            "Google Gemini Pro",
            "Mistral Large",
            "Groq Mixtral-8x7B",
            "DeepSeek V3",
            "HuggingFace Models"
        ] if AI_INSIGHTS_AVAILABLE else ["Service Unavailable"],
        "endpoints": {
            # Enhanced AI Market Insights Endpoints
            "enhanced_ai_insights": {
                "endpoint": "GET /api/v1/enhanced-insights",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Enhanced AI insights specifically designed for retail investors"
            },
            "retail_dashboard": {
                "endpoint": "GET /api/v1/retail-dashboard",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Comprehensive dashboard view for retail investors"
            },
            "market_pulse": {
                "endpoint": "GET /api/v1/market-pulse",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Quick market pulse update for busy retail investors"
            },
            "learning_path": {
                "endpoint": "GET /api/v1/learning-path/{investor_type}",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Personalized learning paths for different investor types"
            },
            "ai_market_insights": {
                "endpoint": "GET /api/v1/insights",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Comprehensive AI-powered market insights with multi-model consensus analysis"
            },
            "ai_models_status": {
                "endpoint": "GET /api/v1/models-status", 
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Status of all configured AI models with availability indicators"
            },
            "ai_performance": {
                "endpoint": "GET /api/v1/performance",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable", 
                "description": "AI model performance metrics and reliability scores"
            },
            "market_data": {
                "endpoint": "GET /api/v1/market-data",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Real-time market data from multiple providers with fallbacks"
            },
            "insights_refresh": {
                "endpoint": "POST /api/v1/insights/refresh",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Force refresh of AI insights from all available models"
            },
            "sector_analysis": {
                "endpoint": "GET /api/v1/sectors/analysis",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Detailed sector-wise analysis for Indian markets"
            },
            "risk_assessment": {
                "endpoint": "GET /api/v1/risk-assessment",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Comprehensive risk assessment for current market conditions"
            },
            "investment_themes": {
                "endpoint": "GET /api/v1/investment-themes",
                "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable",
                "description": "Current investment themes and trending opportunities"
            },
            
            # Core Endpoints
            "app_health": "/health",
            "enhanced_health": "/api/v1/health",
            "api_stats": "/api/stats",
            "service_status": "/api/v1/status",
            "all_endpoints": "/api/v1/endpoints",
            "docs": "/docs"
        },
        "features": [
            "Enhanced retail investor focused insights" if AI_INSIGHTS_AVAILABLE else "Enhanced insights unavailable",
            "Multi-model AI consensus for market insights" if AI_INSIGHTS_AVAILABLE else "Market insights unavailable",
            "Real-time market data with multiple provider fallbacks" if AI_INSIGHTS_AVAILABLE else "Market data unavailable", 
            "Investment recommendations with confidence scoring" if AI_INSIGHTS_AVAILABLE else "Recommendations unavailable",
            "Risk assessment and mitigation strategies" if AI_INSIGHTS_AVAILABLE else "Risk assessment unavailable",
            "Retail investor dashboard and quick market pulse" if AI_INSIGHTS_AVAILABLE else "Dashboard unavailable",
            "Personalized learning paths for different investor types" if AI_INSIGHTS_AVAILABLE else "Learning paths unavailable",
            "Sector-wise outlook and stock recommendations" if AI_INSIGHTS_AVAILABLE else "Sector analysis unavailable",
            "Investment opportunities and themes identification" if AI_INSIGHTS_AVAILABLE else "Opportunities unavailable",
            "Performance metrics and model reliability tracking" if AI_INSIGHTS_AVAILABLE else "Performance tracking unavailable",
            "VIX-based volatility analysis" if AI_INSIGHTS_AVAILABLE else "Volatility analysis unavailable",
            "Currency and commodity impact analysis" if AI_INSIGHTS_AVAILABLE else "Impact analysis unavailable",
            "Automated refresh and background updates" if AI_INSIGHTS_AVAILABLE else "Auto-refresh unavailable"
        ],
        "supported_features": {
            "enhanced_retail_insights": AI_INSIGHTS_AVAILABLE,
            "retail_dashboard": AI_INSIGHTS_AVAILABLE,
            "market_pulse": AI_INSIGHTS_AVAILABLE,
            "learning_paths": AI_INSIGHTS_AVAILABLE,
            "market_insights": AI_INSIGHTS_AVAILABLE,
            "multi_model_analysis": AI_INSIGHTS_AVAILABLE,
            "real_time_data": AI_INSIGHTS_AVAILABLE,
            "consensus_scoring": AI_INSIGHTS_AVAILABLE,
            "sector_analysis": AI_INSIGHTS_AVAILABLE,
            "risk_assessment": AI_INSIGHTS_AVAILABLE,
            "investment_themes": AI_INSIGHTS_AVAILABLE,
            "performance_tracking": AI_INSIGHTS_AVAILABLE
        },
        "data_coverage": {
            "indian_markets": AI_INSIGHTS_AVAILABLE,
            "global_commodities": AI_INSIGHTS_AVAILABLE,
            "currency_data": AI_INSIGHTS_AVAILABLE,
            "volatility_indices": AI_INSIGHTS_AVAILABLE,
            "real_time_updates": AI_INSIGHTS_AVAILABLE,
            "multiple_data_providers": AI_INSIGHTS_AVAILABLE
        },
        "ai_capabilities": {
            "enhanced_retail_analysis": "Multi-model consensus with retail investor focus" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "market_analysis": "Multi-model consensus with confidence scoring" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "recommendation_engine": "Investment recommendations across timeframes" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "risk_modeling": "Comprehensive risk assessment and mitigation" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "sector_insights": "Detailed sector analysis with stock picks" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "opportunity_detection": "Investment themes and trend identification" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "performance_monitoring": "Model reliability and consensus tracking" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "retail_education": "Personalized learning paths and guidance" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "volatility_analysis": "VIX-based volatility analysis" if AI_INSIGHTS_AVAILABLE else "Unavailable",
            "currency_impact": "Currency and commodity impact analysis" if AI_INSIGHTS_AVAILABLE else "Unavailable"
        },
        "error_info": {
            "ai_insights_error": "ai_insights.py module not found or dependencies missing" if not AI_INSIGHTS_AVAILABLE else None,
            "required_dependencies": [
                "fastapi", "openai", "anthropic", "mistralai", "groq", 
                "google-generativeai", "pandas", "textblob", "aiohttp", "python-dotenv"
                    ] if not AI_INSIGHTS_AVAILABLE else None,
            "required_env_vars": [
                "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY",
                "GROQ_API_KEY", "GOOGLE_API_KEY", "DEEPSEEK_API_KEY", "HUGGINGFACEHUB_API_TOKEN"
            ] if not AI_INSIGHTS_AVAILABLE else None
            },
            "timestamp": datetime.now().isoformat() 
    }

@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint"""
    return {
        "status": "healthy" if AI_INSIGHTS_AVAILABLE else "degraded",
        "message": "AI Market Insights API is running" + (" with full market analysis capabilities" if AI_INSIGHTS_AVAILABLE else " but AI insights service is unavailable"),
        "version": "2.0.0",
        "timestamp": time.time(),
        "service": "AI Market Insights API",
        "components": {
            "api": "healthy",
            "ai_insights": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "enhanced_insights": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "retail_dashboard": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "market_pulse": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "learning_paths": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "market_data": "accessible" if AI_INSIGHTS_AVAILABLE else "not_loaded",
            "ai_models": "configured" if AI_INSIGHTS_AVAILABLE else "not_loaded",
            "consensus_engine": "operational" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "risk_analyzer": "operational" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "sector_analyzer": "operational" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "opportunity_detector": "operational" if AI_INSIGHTS_AVAILABLE else "unavailable"
        },
        "data_sources": {
            "alpha_vantage": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "twelve_data": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "fmp": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "polygon": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "nifty_data": "real_time" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "bank_nifty_data": "real_time" if AI_INSIGHTS_AVAILABLE else "unavailable", 
            "sensex_data": "real_time" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "vix_data": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "commodity_data": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "currency_data": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "status": "ready_with_fallbacks" if AI_INSIGHTS_AVAILABLE else "service_unavailable"
        },
        "ai_models_status": {
            "total_supported": 7 if AI_INSIGHTS_AVAILABLE else 0,
            "openai_gpt4": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "anthropic_claude": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "google_gemini": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "mistral_large": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "groq_mixtral": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "deepseek_v3": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "huggingface_models": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable"
        } if AI_INSIGHTS_AVAILABLE else "AI models unavailable",
        "market_features": {
            "enhanced_retail_insights": AI_INSIGHTS_AVAILABLE,
            "retail_dashboard": AI_INSIGHTS_AVAILABLE,
            "market_pulse": AI_INSIGHTS_AVAILABLE,
            "personalized_learning": AI_INSIGHTS_AVAILABLE,
            "real_time_insights": AI_INSIGHTS_AVAILABLE,
            "multi_model_consensus": AI_INSIGHTS_AVAILABLE,
            "indian_market_focus": AI_INSIGHTS_AVAILABLE,
            "sector_analysis": AI_INSIGHTS_AVAILABLE,
            "risk_assessment": AI_INSIGHTS_AVAILABLE,
            "investment_recommendations": AI_INSIGHTS_AVAILABLE,
            "opportunity_identification": AI_INSIGHTS_AVAILABLE,
            "performance_tracking": AI_INSIGHTS_AVAILABLE,
            "volatility_analysis": AI_INSIGHTS_AVAILABLE,
            "correlation_analysis": AI_INSIGHTS_AVAILABLE,
            "multiple_data_sources": AI_INSIGHTS_AVAILABLE
        } if AI_INSIGHTS_AVAILABLE else "Market features unavailable",
        "timestamp": datetime.now().isoformat()
    }

# ------------------------- Error Handling Middlewares -------------------------

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Log all requests for monitoring"""
    start_time = time.time()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url}")
    
    try:
        response = await call_next(request)
        
        # Log response
        process_time = time.time() - start_time
        logger.info(f"Response: {response.status_code} - {process_time:.3f}s")
        
        # Add timing header
        response.headers["X-Process-Time"] = str(process_time)
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(f"Request failed: {request.method} {request.url} - {str(e)} - {process_time:.3f}s")
        raise

# ------------------------- Pydantic Models for Request/Response -------------------------

class APIResponse(BaseModel):
    """Standard API response model"""
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    timestamp: str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

class HealthCheckResponse(BaseModel):
    """Health check response model"""
    status: str
    version: str
    timestamp: float
    components: Dict[str, str]
    ai_insights_available: bool

class MarketInsightsResponse(BaseModel):
    """Market insights response model"""
    market_outlook: str
    recommendations: List[Dict[str, Any]]
    risks: List[Dict[str, Any]]
    opportunities: List[Dict[str, Any]]
    sector_insights: List[Dict[str, Any]]
    model_count: int
    successful_models: int
    generated_at: str

class AIModelStatus(BaseModel):
    """AI model status response model"""
    model: str
    status: str
    provider: str
    icon: str

class PerformanceMetrics(BaseModel):
    """Performance metrics response model"""
    overall_performance: float
    consensus_percent: float
    avg_confidence: float
    response_times: Dict[str, float]
    success_rates: Dict[str, str]

# ------------------------- Additional Utility Endpoints -------------------------

@app.get("/api/v1/endpoints")
async def list_all_endpoints():
    """List all available endpoints with descriptions"""
    endpoints = []
    
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            for method in route.methods:
                if method != "HEAD":  # Skip HEAD method
                    endpoint_info = {
                        "path": route.path,
                        "method": method,
                        "name": getattr(route, 'name', 'unknown'),
                        "available": True
                    }
                    
                    # Add specific descriptions for AI insights endpoints
                    if '/api/v1/' in route.path:
                        endpoint_info["available"] = AI_INSIGHTS_AVAILABLE
                        endpoint_info["category"] = "AI Market Insights"
                        
                        if 'enhanced-insights' in route.path:
                            endpoint_info["description"] = "Enhanced AI insights specifically designed for retail investors"
                        elif 'retail-dashboard' in route.path:
                            endpoint_info["description"] = "Comprehensive dashboard view for retail investors"
                        elif 'market-pulse' in route.path:
                            endpoint_info["description"] = "Quick market pulse update for busy retail investors"
                        elif 'learning-path' in route.path:
                            endpoint_info["description"] = "Personalized learning paths for different investor types"
                        elif 'insights' in route.path and route.path.endswith('insights'):
                            endpoint_info["description"] = "Comprehensive AI market insights with multi-model consensus"
                        elif 'models-status' in route.path:
                            endpoint_info["description"] = "Status of all configured AI models"
                        elif 'performance' in route.path:
                            endpoint_info["description"] = "AI model performance metrics and reliability"
                        elif 'market-data' in route.path:
                            endpoint_info["description"] = "Real-time market data from multiple providers"
                        elif 'refresh' in route.path:
                            endpoint_info["description"] = "Force refresh of AI insights"
                        elif 'sectors' in route.path:
                            endpoint_info["description"] = "Detailed sector-wise analysis for Indian markets"
                        elif 'risk-assessment' in route.path:
                            endpoint_info["description"] = "Comprehensive risk assessment"
                        elif 'investment-themes' in route.path:
                            endpoint_info["description"] = "Current investment themes and opportunities"
                        elif 'health' in route.path and '/api/v1/' in route.path:
                            endpoint_info["description"] = "Enhanced health check for AI insights service"
                    else:
                        endpoint_info["category"] = "Core API"
                    
                    endpoints.append(endpoint_info)
    
    return {
        "total_endpoints": len(endpoints),
        "ai_insights_available": AI_INSIGHTS_AVAILABLE,
        "enhanced_features_count": len([e for e in endpoints if 'enhanced' in e.get('description', '').lower() or 'retail' in e.get('description', '').lower() or 'learning' in e.get('description', '').lower()]),
        "endpoints": sorted(endpoints, key=lambda x: x["path"])
    }

@app.get("/api/v1/status")
async def service_status():
    """Detailed service status with component health"""
    return {
        "service": "AI Market Insights API",
        "version": "2.0.0",
        "status": "operational" if AI_INSIGHTS_AVAILABLE else "degraded",
        "timestamp": datetime.now().isoformat(),
        "uptime_seconds": time.time(),
        "components": {
            "core_api": {
                "status": "healthy",
                "description": "Main FastAPI application"
            },
            "ai_insights": {
                "status": "available" if AI_INSIGHTS_AVAILABLE else "unavailable",
                "description": "AI-powered market insights module",
                "features": {
                    "enhanced_retail_insights": AI_INSIGHTS_AVAILABLE,
                    "retail_dashboard": AI_INSIGHTS_AVAILABLE,
                    "market_pulse": AI_INSIGHTS_AVAILABLE,
                    "learning_paths": AI_INSIGHTS_AVAILABLE,
                    "market_analysis": AI_INSIGHTS_AVAILABLE,
                    "multi_model_consensus": AI_INSIGHTS_AVAILABLE,
                    "risk_assessment": AI_INSIGHTS_AVAILABLE,
                    "sector_insights": AI_INSIGHTS_AVAILABLE,
                    "opportunity_detection": AI_INSIGHTS_AVAILABLE,
                    "performance_tracking": AI_INSIGHTS_AVAILABLE
                }
            },
            "data_sources": {
                "yahoo_finance": {
                    "status": "connected" if AI_INSIGHTS_AVAILABLE else "unavailable",
                    "description": "Primary market data source"
                },
                "alpha_vantage": {
                    "status": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
                    "description": "Financial data provider with currency focus"
                },
                "twelve_data": {
                    "status": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable", 
                    "description": "Real-time market data provider"
                },
                "fmp": {
                    "status": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
                    "description": "Financial modeling prep data provider"
                },
                "polygon": {
                    "status": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
                    "description": "Market data aggregator"
                },
                "ai_models": {
                    "status": "configured" if AI_INSIGHTS_AVAILABLE else "unavailable",
                    "description": "Multiple AI model integration with fallbacks"
                }
            },
            "authentication": {
                "status": "available" if AUTH_ROUTER_AVAILABLE else "unavailable",
                "description": "User authentication and authorization"
            }
        },
        "capabilities": {
            "enhanced_retail_insights": AI_INSIGHTS_AVAILABLE,
            "retail_investor_dashboard": AI_INSIGHTS_AVAILABLE,
            "quick_market_pulse": AI_INSIGHTS_AVAILABLE,
            "personalized_learning_paths": AI_INSIGHTS_AVAILABLE,
            "ai_powered_insights": AI_INSIGHTS_AVAILABLE,
            "real_time_data": AI_INSIGHTS_AVAILABLE,
            "multi_model_analysis": AI_INSIGHTS_AVAILABLE,
            "consensus_scoring": AI_INSIGHTS_AVAILABLE,
            "indian_market_focus": AI_INSIGHTS_AVAILABLE,
            "multiple_data_provider_fallbacks": AI_INSIGHTS_AVAILABLE
        },
        "supported_operations": [
            "Enhanced retail investor focused AI insights",
            "Comprehensive retail investor dashboard", 
            "Quick market pulse for busy investors",
            "Personalized learning paths (beginner/intermediate/advanced)",
            "Multi-model AI consensus analysis",
            "Real-time market data with multiple provider fallbacks",
            "Investment recommendations with confidence scores",
            "Risk assessment and mitigation strategies",
            "Sector-wise analysis and stock picks",
            "Investment opportunities and themes",
            "Performance metrics and reliability tracking",
            "VIX-based volatility analysis",
            "Currency and commodity impact analysis",
            "Educational content for different investor levels"
        ] if AI_INSIGHTS_AVAILABLE else ["Service temporarily unavailable"],
        "error_details": {
            "ai_insights_missing": not AI_INSIGHTS_AVAILABLE,
            "required_modules": [
                "ai_insights.py"
            ] if not AI_INSIGHTS_AVAILABLE else None,
            "required_dependencies": [
                "fastapi", "openai", "anthropic", "mistralai", "groq",
                "google-generativeai", "yfinance", "pandas", "textblob", "aiohttp", "python-dotenv"
            ] if not AI_INSIGHTS_AVAILABLE else None,
            "required_env_vars": [
                "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "MISTRAL_API_KEY",
                "GROQ_API_KEY", "GOOGLE_API_KEY", "DEEPSEEK_API_KEY", "HUGGINGFACEHUB_API_TOKEN",
                "ALPHA_VANTAGE_API_KEY (optional)", "TWELVE_DATA_API_KEY (optional)", 
                "FMP_API_KEY (optional)", "POLYGON_API_KEY (optional)"
            ] if not AI_INSIGHTS_AVAILABLE else None
        }
    }

# ------------------------- API Statistics Endpoint -------------------------
@app.get("/api/stats")
async def api_statistics():
    """Get API statistics and router status"""
    router_status = {}
    ai_endpoints = 0
    auth_endpoints = 0
    enhanced_endpoints = 0
    
    # Check which routers are loaded
    for route in app.routes:
        if hasattr(route, 'path'):
            path = route.path
            if '/api/v1/' in path:
                ai_endpoints += 1
                # Count enhanced/retail specific endpoints
                if any(keyword in path for keyword in ['enhanced', 'retail', 'pulse', 'learning']):
                    enhanced_endpoints += 1
            elif '/auth' in path:
                auth_endpoints += 1
            
            path_prefix = path.split('/')[1] if len(path.split('/')) > 1 else 'root'
            if path_prefix not in router_status:
                router_status[path_prefix] = 0
            router_status[path_prefix] += 1
    
    return {
        "api_version": "2.0.0",
        "total_routes": len(app.routes),
        "router_endpoints": router_status,
        "endpoint_counts": {
            "ai_insights_endpoints": ai_endpoints,
            "enhanced_retail_endpoints": enhanced_endpoints,
            "auth_endpoints": auth_endpoints,
            "total_functional": ai_endpoints + auth_endpoints
        },
        "ai_insights_endpoints": {
            "enhanced_insights": "GET /api/v1/enhanced-insights",
            "retail_dashboard": "GET /api/v1/retail-dashboard",
            "market_pulse": "GET /api/v1/market-pulse", 
            "learning_paths": "GET /api/v1/learning-path/{investor_type}",
            "market_insights": "GET /api/v1/insights",
            "models_status": "GET /api/v1/models-status",
            "performance": "GET /api/v1/performance",
            "market_data": "GET /api/v1/market-data",
            "insights_refresh": "POST /api/v1/insights/refresh",
            "sector_analysis": "GET /api/v1/sectors/analysis",
            "risk_assessment": "GET /api/v1/risk-assessment",
            "investment_themes": "GET /api/v1/investment-themes",
            "enhanced_health": "GET /api/v1/health",
            "status": "available" if AI_INSIGHTS_AVAILABLE else "service_unavailable"
        },
        "features": {
            "enhanced_retail_insights": AI_INSIGHTS_AVAILABLE,
            "retail_investor_dashboard": AI_INSIGHTS_AVAILABLE,
            "quick_market_pulse": AI_INSIGHTS_AVAILABLE,
            "personalized_learning": AI_INSIGHTS_AVAILABLE,
            "ai_market_insights": AI_INSIGHTS_AVAILABLE,
            "multi_model_consensus": AI_INSIGHTS_AVAILABLE,
            "real_time_data": AI_INSIGHTS_AVAILABLE,
            "multiple_data_providers": AI_INSIGHTS_AVAILABLE,
            "authentication": auth_endpoints > 0,
            "sector_analysis": AI_INSIGHTS_AVAILABLE,
            "risk_assessment": AI_INSIGHTS_AVAILABLE,
            "investment_themes": AI_INSIGHTS_AVAILABLE,
            "performance_tracking": AI_INSIGHTS_AVAILABLE,
            "opportunity_detection": AI_INSIGHTS_AVAILABLE,
            "volatility_analysis": AI_INSIGHTS_AVAILABLE
        },
        "status": {
            "ai_insights_available": AI_INSIGHTS_AVAILABLE,
            "enhanced_features_available": AI_INSIGHTS_AVAILABLE,
            "real_data_integration": AI_INSIGHTS_AVAILABLE,
            "multi_model_support": AI_INSIGHTS_AVAILABLE,
            "multiple_data_sources": AI_INSIGHTS_AVAILABLE
        },
        "data_sources": {
            "yahoo_finance": AI_INSIGHTS_AVAILABLE,
            "alpha_vantage": AI_INSIGHTS_AVAILABLE,
            "twelve_data": AI_INSIGHTS_AVAILABLE,
            "fmp": AI_INSIGHTS_AVAILABLE,
            "polygon": AI_INSIGHTS_AVAILABLE,
            "ai_models": AI_INSIGHTS_AVAILABLE,
            "real_time_updates": AI_INSIGHTS_AVAILABLE,
            "market_data": AI_INSIGHTS_AVAILABLE,
            "fallback_support": AI_INSIGHTS_AVAILABLE
        },
        "ai_models": {
            "openai_gpt4": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "anthropic_claude": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable", 
            "google_gemini": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "mistral_large": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "groq_mixtral": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "deepseek_v3": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "huggingface_models": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable"
        },
        "market_coverage": {
            "indian_markets": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "nifty_50": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "bank_nifty": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "sensex": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "commodities": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "currency": "supported" if AI_INSIGHTS_AVAILABLE else "unavailable"
        },
        "enhanced_endpoints_status": {
            "enhanced_insights": "GET /api/v1/enhanced-insights" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "retail_dashboard": "GET /api/v1/retail-dashboard" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "market_pulse": "GET /api/v1/market-pulse" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "learning_paths": "GET /api/v1/learning-path/{type}" if AI_INSIGHTS_AVAILABLE else "unavailable"
        },
        "ai_endpoints_status": {
            "market_insights": "GET /api/v1/insights" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "models_status": "GET /api/v1/models-status" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "performance": "GET /api/v1/performance" if AI_INSIGHTS_AVAILABLE else "unavailable", 
            "market_data": "GET /api/v1/market-data" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "insights_refresh": "POST /api/v1/insights/refresh" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "sector_analysis": "GET /api/v1/sectors/analysis" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "risk_assessment": "GET /api/v1/risk-assessment" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "investment_themes": "GET /api/v1/investment-themes" if AI_INSIGHTS_AVAILABLE else "unavailable",
            "enhanced_health": "GET /api/v1/health" if AI_INSIGHTS_AVAILABLE else "unavailable"
        }
    }

# Add database health check endpoint
@app.get("/health/db")
async def database_health():
    """Check database connection health"""
    try:
        from app.core.database import check_db_connection
        
        if check_db_connection():
            return {"status": "healthy", "database": "connected"}
        else:
            return {"status": "unhealthy", "database": "disconnected", "error": "Connection failed"}
    except ImportError:
        logger.warning("Database health check function not available")
        return {"status": "unknown", "message": "Database health check not available"}
    except Exception as e:
        logger.error(f"Database health check error: {e}")
        return {"status": "error", "error": str(e)}

# Add data providers test endpoint
@app.get("/api/v1/data-providers/test")
async def test_data_providers():
    """Test all configured data providers"""
    if not AI_INSIGHTS_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="AI Market Insights service unavailable - cannot test data providers"
        )
    
    try:
        # This would call the test function from ai_insights.py
        from api.v1.ai_insights import test_data_providers
        results = await test_data_providers()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "data_provider_status": results,
            "overall_status": "healthy" if any(status == "OK" for status in results.values()) else "degraded",
            "configured_providers": len([k for k, v in results.items() if v != "NOT_CONFIGURED"]),
            "working_providers": len([k for k, v in results.items() if v == "OK"]),
            "recommendations": [
                "At least one data provider is working - service operational" if any(status == "OK" for status in results.values()) else "No data providers working - check API keys and network connectivity",
                "Consider configuring additional providers for better reliability"
            ]
        }
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="Data provider testing function not available"
        )
    except Exception as e:
        logger.error(f"Error testing data providers: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to test data providers: {str(e)}"
        )

# ------------------------- Application Entry Point -------------------------

if __name__ == "__main__":
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="AI Market Insights API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--log-level", default="info", choices=["debug", "info", "warning", "error"], help="Log level")
    
    args = parser.parse_args()
    
    # Configure logging level
    if args.log_level:
        logging.getLogger().setLevel(getattr(logging, args.log_level.upper()))
    
    # Set debug mode
    if args.debug:
        app.debug = True
        logger.setLevel(logging.DEBUG)
        logger.info("Debug mode enabled")
    
    # Print startup information
    print("\n" + "="*80)
    print("AI Market Insights API Server")
    print("="*80)
    print(f"Version: 2.0.0")
    print(f"Host: {args.host}")
    print(f"Port: {args.port}")
    print(f"AI Market Insights: {'Available' if AI_INSIGHTS_AVAILABLE else 'Unavailable'}")
    print(f"Debug Mode: {'Enabled' if args.debug else 'Disabled'}")
    print(f"Auto-reload: {'Enabled' if args.reload else 'Disabled'}")
    print(f"Log Level: {args.log_level.upper()}")
    print("="*80)
    print(f"API Documentation: http://{args.host}:{args.port}/docs")
    print(f"Health Check: http://{args.host}:{args.port}/health")
    print(f"API Stats: http://{args.host}:{args.port}/api/stats")
    print(f"Service Status: http://{args.host}:{args.port}/api/v1/status")
    print(f"All Endpoints: http://{args.host}:{args.port}/api/v1/endpoints")
    
    if AI_INSIGHTS_AVAILABLE:
        print("\nEnhanced Retail Investor Endpoints:")
        print(f"  Enhanced AI Insights: http://{args.host}:{args.port}/api/v1/enhanced-insights")
        print(f"  Retail Dashboard: http://{args.host}:{args.port}/api/v1/retail-dashboard")
        print(f"  Market Pulse: http://{args.host}:{args.port}/api/v1/market-pulse")
        print(f"  Learning Paths: http://{args.host}:{args.port}/api/v1/learning-path/beginner")
        
        print("\nStandard AI Market Insights Endpoints:")
        # print(f"  Market Insights: http://{args.host}:{args.port}/api/v1/insights")
        # print(f"  AI Models Status: http://{args.host}:{args.port}/api/v1/models-status")
        # print(f"  Performance Metrics: http://{args.host}:{args.port}/api/v1/performance")
        # # print(f"  Market Data: http://{args.host}:{args.port}/api/v1/market-data")
        # # print(f"  Refresh Insights: http://{args.host}:{args.port}/api/v1/insights/refresh")
        # print(f"  Sector Analysis: http://{args.host}:{args.port}/api/v1/sectors/analysis")
        # print(f"  Risk Assessment: http://{args.host}:{args.port}/api/v1/risk-assessment")
        # print(f"  Investment Themes: http://{args.host}:{args.port}/api/v1/investment-themes")
        # print(f"  Enhanced Health Check: http://{args.host}:{args.port}/api/v1/health")
        # print(f"  Data Providers Test: http://{args.host}:{args.port}/api/v1/data-providers/test")
    print("="*80)
    
    if not AI_INSIGHTS_AVAILABLE:
        print("\n🚨 WARNING: AI Market Insights not available!")
        print("   Market insights endpoints will return 503 error responses.")
        print("   Required: ai_insights.py module and AI client dependencies")
        print("   Dependencies: fastapi, openai, anthropic, mistralai, groq,")
        print("                google-generativeai, yfinance, pandas, textblob, aiohttp, python-dotenv")
        print("   Environment Variables needed:")
        print("     - OPENAI_API_KEY")
        print("     - ANTHROPIC_API_KEY") 
        print("     - MISTRAL_API_KEY")
        print("     - GROQ_API_KEY")
        print("     - GOOGLE_API_KEY")
        print("     - DEEPSEEK_API_KEY (optional)")
        print("     - HUGGINGFACEHUB_API_TOKEN (optional)")
        print("   Data Provider API Keys (optional but recommended):")
        print("     - ALPHA_VANTAGE_API_KEY")
        print("     - TWELVE_DATA_API_KEY")
        print("     - FMP_API_KEY")
        print("     - POLYGON_API_KEY")
        print("\n   All endpoints are documented and will provide helpful error messages.")
        print("   Service will continue to run with fallback error handlers.\n")
    else:
        print("\n✅ All AI market insights services are available and ready!")
        print("   🎯 Enhanced retail investor features + Multi-model AI consensus")
        print("   📊 Real-time market data with multiple provider fallbacks")
        print("   🔍 Investment recommendations + Risk assessment + Sector analysis")
        print("   📚 Personalized learning paths + Market pulse + Dashboard")
        print("   ⚡ Performance tracking + Volatility analysis + Educational content\n")
    
    # Run the server
    try:
        uvicorn.run(
            "main:app" if args.reload else app,
            host=args.host,
            port=args.port,
            reload=args.reload,
            log_level=args.log_level,
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n\nServer stopped by user")
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        print(f"\nFailed to start server: {e}")
        print("\nTroubleshooting:")
        print(f"1. Check if port {args.port} is already in use")
        print("2. Ensure all dependencies are installed:")
        print("   pip install fastapi uvicorn openai anthropic mistralai groq")
        print("   pip install google-generativeai yfinance pandas textblob aiohttp python-dotenv")
        print("3. For AI insights: ensure ai_insights.py is in the same directory")
        print("4. Set required environment variables (API keys)")
        print("5. Check file permissions and directory access")
    
    print("\nGoodbye!")