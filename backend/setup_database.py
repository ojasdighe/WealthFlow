#!/usr/bin/env python3
"""
Database setup script for WealthFlow API
Run this script to create the PostgreSQL database and tables
"""

import os
import sys
import logging
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection parameters
DB_HOST = "localhost"
DB_PORT = "5432"
DB_USER = "postgres"
DB_PASSWORD = "admin123"
DB_NAME = "wealthflow"

def create_database():
    """Create the wealthflow database if it doesn't exist"""
    try:
        # Connect to PostgreSQL server (not to a specific database)
        logger.info("Connecting to PostgreSQL server...")
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database="postgres"  # Connect to default postgres database
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (DB_NAME,))
        exists = cursor.fetchone()
        
        if not exists:
            logger.info(f"Creating database '{DB_NAME}'...")
            cursor.execute(f'CREATE DATABASE "{DB_NAME}"')
            logger.info(f"✅ Database '{DB_NAME}' created successfully!")
        else:
            logger.info(f"✅ Database '{DB_NAME}' already exists")
        
        cursor.close()
        conn.close()
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ PostgreSQL error: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Error creating database: {e}")
        return False

def setup_environment():
    """Set up environment variables"""
    os.environ["DATABASE_URL"] = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    logger.info("✅ Environment variables set")

def create_tables():
    """Create database tables using SQLAlchemy"""
    try:
        # Import after setting environment variables
        from app.core.database import init_db
        
        logger.info("Creating database tables...")
        if init_db():
            logger.info("✅ Database tables created successfully!")
            return True
        else:
            logger.error("❌ Failed to create database tables")
            return False
            
    except ImportError as e:
        logger.error(f"❌ Import error: {e}")
        logger.error("Make sure you're running this from the correct directory with all dependencies installed")
        return False
    except Exception as e:
        logger.error(f"❌ Error creating tables: {e}")
        return False

def test_connection():
    """Test database connection"""
    try:
        from app.core.database import check_db_connection
        
        logger.info("Testing database connection...")
        if check_db_connection():
            logger.info("✅ Database connection test successful!")
            return True
        else:
            logger.error("❌ Database connection test failed")
            return False
            
    except Exception as e:
        logger.error(f"❌ Error testing connection: {e}")
        return False

def main():
    """Main setup function"""
    logger.info("🚀 Starting WealthFlow Database Setup...")
    
    # Step 1: Create database
    if not create_database():
        logger.error("❌ Failed to create database. Exiting.")
        sys.exit(1)
    
    # Step 2: Set environment variables
    setup_environment()
    
    # Step 3: Create tables
    if not create_tables():
        logger.error("❌ Failed to create tables. Exiting.")
        sys.exit(1)
    
    # Step 4: Test connection
    if not test_connection():
        logger.error("❌ Connection test failed. Exiting.")
        sys.exit(1)
    
    logger.info("🎉 Database setup completed successfully!")
    logger.info(f"Database URL: postgresql://{DB_USER}:***@{DB_HOST}:{DB_PORT}/{DB_NAME}")
    logger.info("You can now start the FastAPI server with: python main.py")

if __name__ == "__main__":
    main()