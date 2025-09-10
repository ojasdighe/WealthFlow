from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError, SQLAlchemyError
import logging
import os

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import settings with fallback
try:
    from app.core.config import settings
    DATABASE_URL = settings.DATABASE_URL
except ImportError:
    try:
        from core.config import settings
        DATABASE_URL = settings.DATABASE_URL
    except ImportError:
        DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:admin123@localhost:5432/wealthflow")
        logger.warning("Using environment variable for DATABASE_URL")

# Create engine with PostgreSQL-specific settings
try:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,  # Verify connections before use
        pool_recycle=300,    # Recycle connections every 5 minutes
        echo=False,          # Set to True for SQL query logging
        connect_args={"connect_timeout": 10}  # Connection timeout
    )
    logger.info("✅ Database engine created successfully")
except Exception as e:
    logger.error(f"❌ Failed to create database engine: {e}")
    # Create a dummy engine that will fail gracefully
    engine = None

# Create SessionLocal only if engine exists
if engine:
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
else:
    SessionLocal = None

Base = declarative_base()

def get_db():
    """Database dependency for FastAPI"""
    if not SessionLocal:
        raise RuntimeError("Database not initialized")
    
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

def create_tables():
    """Create all database tables - call this once during setup"""
    if not engine:
        logger.error("❌ Cannot create tables: Database engine not available")
        return False
        
    try:
        # Import all models here to ensure they're registered with Base
        try:
            from app.models.user import User
        except ImportError:
            try:
                from models.user import User
            except ImportError:
                logger.warning("⚠️ User model not found, skipping table creation")
                return False
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created successfully!")
        return True
    except Exception as e:
        logger.error(f"❌ Error creating database tables: {e}")
        return False

def check_db_connection():
    """Check if database connection is working"""
    if not engine:
        logger.error("❌ Database engine not available")
        return False
        
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            result.fetchone()
        logger.info("✅ Database connection successful!")
        return True
    except OperationalError as e:
        logger.error(f"❌ Database connection failed: {e}")
        if "does not exist" in str(e).lower():
            logger.error("Make sure the database 'wealthflow' exists in PostgreSQL")
        elif "password authentication failed" in str(e).lower():
            logger.error("Check your database credentials")
        elif "could not connect" in str(e).lower():
            logger.error("Make sure PostgreSQL is running")
        return False
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False

def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    try:
        # Parse the DATABASE_URL to get connection info
        if "postgresql://" in DATABASE_URL:
            # Extract database name and create connection to postgres db
            parts = DATABASE_URL.replace("postgresql://", "").split("/")
            if len(parts) >= 2:
                db_name = parts[-1]
                base_url = "postgresql://" + "/".join(parts[:-1]) + "/postgres"
                
                # Connect to postgres database to create our target database
                temp_engine = create_engine(base_url)
                with temp_engine.connect() as conn:
                    conn.execute(text("COMMIT"))  # End any transaction
                    # Check if database exists
                    result = conn.execute(
                        text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                        {"db_name": db_name}
                    )
                    if not result.fetchone():
                        conn.execute(text(f"CREATE DATABASE {db_name}"))
                        logger.info(f"✅ Created database '{db_name}'")
                    else:
                        logger.info(f"✅ Database '{db_name}' already exists")
                temp_engine.dispose()
                return True
    except Exception as e:
        logger.error(f"❌ Error creating database: {e}")
        return False

def init_db():
    """Initialize the database - create database, tables and check connection"""
    logger.info("🔄 Initializing database...")
    
    if not engine:
        logger.error("❌ Database engine not available - skipping initialization")
        return False
    
    # Try to create database if it doesn't exist
    create_database_if_not_exists()
    
    # Check connection
    if not check_db_connection():
        logger.error("❌ Database connection failed - skipping table creation")
        return False
    
    # Create tables
    if not create_tables():
        logger.error("❌ Table creation failed")
        return False
        
    logger.info("🎉 Database initialization completed!")
    return True

# Health check function
def get_db_status():
    """Get database status for health checks"""
    if not engine:
        return {"status": "unavailable", "error": "Database engine not configured"}
    
    try:
        if check_db_connection():
            return {"status": "healthy", "database": "connected"}
        else:
            return {"status": "unhealthy", "database": "connection_failed"}
    except Exception as e:
        return {"status": "error", "error": str(e)}