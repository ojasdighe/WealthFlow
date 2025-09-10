#!/usr/bin/env python3
"""
Startup script for WealthFlow API
This script sets up the environment and starts the FastAPI server
"""

import os
import sys
import logging
import subprocess
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_env_file():
    """Load environment variables from .env file if it exists"""
    env_file = Path(".env")
    if env_file.exists():
        logger.info("Loading environment variables from .env file...")
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value
        logger.info("✅ Environment variables loaded")
    else:
        logger.info("No .env file found, using system environment variables")

def set_default_env():
    """Set default environment variables if not already set"""
    defaults = {
        "DATABASE_URL": "postgresql://postgres:admin123@localhost:5432/wealthflow",
        "SECRET_KEY": "your-secret-key-change-in-production",
        "PORT": "8000"
    }
    
    for key, value in defaults.items():
        if key not in os.environ:
            os.environ[key] = value
            logger.info(f"Set default {key}")

def check_database():
    """Check if database connection is working"""
    try:
        from app.core.database import check_db_connection
        if check_db_connection():
            logger.info("✅ Database connection verified")
            return True
        else:
            logger.error("❌ Database connection failed")
            return False
    except Exception as e:
        logger.error(f"❌ Database check error: {e}")
        return False

def run_server():
    """Start the FastAPI server"""
    port = os.getenv("PORT", "8000")
    logger.info(f"🚀 Starting FastAPI server on port {port}...")
    
    try:
        import uvicorn
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=int(port),
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")

def main():
    """Main function"""
    logger.info("🚀 Starting WealthFlow API...")
    
    # Load environment variables
    load_env_file()
    set_default_env()
    
    # Check database connection
    if not check_database():
        logger.error("❌ Database connection failed. Please run setup_database.py first")
        logger.info("Run: python setup_database.py")
        sys.exit(1)
    
    # Start server
    run_server()

if __name__ == "__main__":
    main()