# create_tables.py - Run this once to create your database tables
from backend.app.core.database import Base, engine
from backend.app.models.user import User  # Import all your models

def create_tables():
    """Create all database tables"""
    print("Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables created successfully!")
    except Exception as e:
        print(f"❌ Error creating tables: {e}")

if __name__ == "__main__":
    create_tables()