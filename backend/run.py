#!/usr/bin/env python3
"""
WealthFlow API Startup Script
This script handles the proper initialization and startup of the WealthFlow API
"""

import os
import sys
import logging
import uvicorn
from pathlib import Path

# Add the current directory to Python path
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_environment():
    """Check and display environment configuration"""
    logger.info("🔍 Checking environment configuration...")
    
    # Database configuration
    db_url = os.getenv("DATABASE_URL", "postgresql://postgres:admin123@localhost:5432/wealthflow")
    logger.info(f"Database URL: {db_url.replace(':', ':***').split('@')[0]}@{db_url.split('@')[1] if '@' in db_url else 'localhost'}")
    
    # API Keys
    api_keys = {
        "OpenAI": "OPENAI_API_KEY",
        "Anthropic": "ANTHROPIC_API_KEY",
        "Gemini": "GOOGLE_API_KEY",
        "Mistral": "MISTRAL_API_KEY",
        "Groq": "GROQ_API_KEY",
        "DeepSeek": "DEEPSEEK_API_KEY"
    }
    
    configured_keys = []
    for name, env_var in api_keys.items():
        if os.getenv(env_var):
            configured_keys.append(name)
    
    if configured_keys:
        logger.info(f"✅ Configured AI providers: {', '.join(configured_keys)}")
    else:
        logger.warning("⚠️ No AI API keys configured - AI analysis will not work")
    
    # Google OAuth
    if os.getenv("GOOGLE_CLIENT_ID"):
        logger.info("✅ Google OAuth configured")
    else:
        logger.warning("⚠️ Google OAuth not configured")
    
    # Secret key
    if os.getenv("SECRET_KEY"):
        logger.info("✅ Secret key configured")
    else:
        logger.warning("⚠️ Using default secret key (change for production)")

def test_database_connection():
    """Test database connection before starting the server"""
    logger.info("🔍 Testing database connection...")
    
    try:
        from app.core.database import check_db_connection, init_db
        
        if check_db_connection():
            logger.info("✅ Database connection successful")
            
            # Try to initialize database
            if init_db():
                logger.info("✅ Database initialization successful")
                return True
            else:
                logger.warning("⚠️ Database initialization failed - continuing without database")
                return False
        else:
            logger.warning("⚠️ Database connection failed - continuing without database")
            return False
    except ImportError as e:
        logger.warning(f"⚠️ Database module import failed: {e} - continuing without database")
        return False
    except Exception as e:
        logger.error(f"❌ Database test failed: {e} - continuing without database")
        return False

def main():
    """Main startup function"""
    logger.info("🚀 Starting WealthFlow API...")
    
    # Check environment
    check_environment()
    
    # Test database (non-blocking)
    test_database_connection()
    
    # Get configuration
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    reload = os.getenv("RELOAD", "true").lower() == "true"
    
    logger.info(f"🌐 Starting server on {host}:{port}")
    logger.info(f"🔄 Reload mode: {'enabled' if reload else 'disabled'}")
    
    try:
        # Import the app
        from main import app
        
        # Start the server
        uvicorn.run(
            "main:app",
            host=host,
            port=port,
            reload=reload,
            log_level="info",
            access_log=True
        )
    except ImportError as e:
        logger.error(f"❌ Failed to import main app: {e}")
        logger.error("Make sure main.py exists and is properly configured")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Server startup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()