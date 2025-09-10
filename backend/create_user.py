#!/usr/bin/env python3
"""
Fix Database Schema and Create Test Users
Handles schema mismatches and creates test users for authentication
"""

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Also add the app directory
app_dir = backend_dir / "app"
if str(app_dir) not in sys.path:
    sys.path.insert(0, str(app_dir))

def fix_database_schema():
    """Fix database schema issues by adding missing columns"""
    print("🔧 Fixing Database Schema...")
    print("=" * 50)
    
    try:
        from app.core.database import engine
        from sqlalchemy import text
        
        if not engine:
            print("❌ Database engine not available")
            return False
            
        with engine.connect() as conn:
            # Start a transaction
            trans = conn.begin()
            
            try:
                # Check if users table exists
                result = conn.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND table_name = 'users'
                    );
                """))
                
                table_exists = result.scalar()
                
                if not table_exists:
                    print("📋 Users table doesn't exist, will be created automatically")
                    trans.commit()
                    return True
                
                # Check existing columns
                result = conn.execute(text("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'users' 
                    AND table_schema = 'public'
                    ORDER BY column_name;
                """))
                
                existing_columns = [row[0] for row in result.fetchall()]
                print(f"📋 Existing columns: {existing_columns}")
                
                # Define required columns with their types
                required_columns = {
                    'picture': 'TEXT',
                    'email_verified': 'BOOLEAN DEFAULT FALSE',
                    'created_at': 'TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP',
                    'updated_at': 'TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP'
                }
                
                # Add missing columns
                columns_added = []
                for column_name, column_type in required_columns.items():
                    if column_name not in existing_columns:
                        try:
                            conn.execute(text(f"ALTER TABLE users ADD COLUMN {column_name} {column_type}"))
                            columns_added.append(column_name)
                            print(f"   ✅ Added column: {column_name}")
                        except Exception as e:
                            print(f"   ⚠️  Failed to add {column_name}: {e}")
                
                if columns_added:
                    print(f"✅ Added {len(columns_added)} missing columns")
                else:
                    print("✅ All required columns already exist")
                
                trans.commit()
                return True
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Error fixing schema: {e}")
                return False
                
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   💡 Try running this from the backend directory:")
        print("   cd /path/to/your/backend && python fix_db.py")
        return False
    except Exception as e:
        print(f"❌ Schema fix failed: {e}")
        return False

def create_tables_fresh():
    """Create tables using SQLAlchemy models"""
    print("\n🏗️  Creating tables from models...")
    
    try:
        from app.core.database import Base, engine
        from app.models.user import User  # Import to register with Base
        
        if not engine:
            print("❌ Database engine not available")
            return False
            
        # Drop and recreate tables (be careful in production!)
        print("   ⚠️  Dropping existing tables...")
        Base.metadata.drop_all(bind=engine)
        
        print("   🏗️  Creating fresh tables...")
        Base.metadata.create_all(bind=engine)
        
        print("   ✅ Tables created successfully")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   💡 Make sure you're in the correct directory and dependencies are installed")
        return False
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False

def create_test_users():
    """Create test users in the database"""
    print("\n👤 Creating Test Users...")
    print("=" * 50)
    
    try:
        from app.core.database import SessionLocal
        from app.models.user import User
        from app.core.security import get_password_hash
        from sqlalchemy.exc import IntegrityError
        
        # Create database session
        db = SessionLocal()
        
        # Test users to create
        test_users = [
            {
                "name": "Test User",
                "email": "test@example.com", 
                "password": "testpassword123",
                "role": "advisor"
            },
            {
                "name": "Demo Admin",
                "email": "admin@wealthflow.com",
                "password": "admin123",
                "role": "admin"
            },
            {
                "name": "Demo Analyst", 
                "email": "analyst@wealthflow.com",
                "password": "analyst123",
                "role": "analyst"
            },
            {
                "name": "Jane Advisor",
                "email": "advisor@wealthflow.com", 
                "password": "advisor123",
                "role": "advisor"
            }
        ]
        
        print(f"Creating {len(test_users)} test users...")
        created_count = 0
        
        for user_data in test_users:
            try:
                # Check if user already exists
                existing_user = db.query(User).filter(User.email == user_data["email"]).first()
                if existing_user:
                    print(f"   ⚠️  User {user_data['email']} already exists - skipping")
                    continue
                
                # Hash the password
                hashed_password = get_password_hash(user_data["password"])
                
                # Create user using SQLAlchemy model directly
                new_user = User(
                    name=user_data["name"],
                    email=user_data["email"],
                    hashed_password=hashed_password,
                    role=user_data["role"],
                    is_active=True,
                    email_verified=True,
                    picture=None,  # Set to None initially
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )
                
                db.add(new_user)
                db.commit()
                db.refresh(new_user)
                
                created_count += 1
                print(f"   ✅ Created user: {user_data['name']} ({user_data['email']}) - Role: {user_data['role']}")
                
            except IntegrityError as e:
                db.rollback()
                print(f"   ⚠️  User {user_data['email']} already exists (integrity error)")
            except Exception as e:
                db.rollback()
                print(f"   ❌ Failed to create {user_data['email']}: {e}")
        
        db.close()
        
        print(f"\n✅ Created {created_count} new users!")
        
        if created_count > 0:
            print("\n📝 Login Credentials:")
            print("=" * 30)
            for user in test_users:
                print(f"Email: {user['email']}")
                print(f"Password: {user['password']}")
                print(f"Role: {user['role']}")
                print("-" * 30)
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   💡 Check that your app modules are correctly structured")
        return False
    except Exception as e:
        print(f"❌ Error creating test users: {e}")
        import traceback
        print(f"   Full traceback: {traceback.format_exc()}")
        return False

def list_users():
    """List all users in database"""
    print("\n📋 Existing Users")
    print("=" * 30)
    
    try:
        from app.core.database import SessionLocal
        from app.models.user import User
        
        db = SessionLocal()
        users = db.query(User).all()
        
        if not users:
            print("No users found in database")
        else:
            print(f"Found {len(users)} users:")
            print("-" * 80)
            print(f"{'ID':<4} {'Name':<20} {'Email':<30} {'Role':<10} {'Active':<8}")
            print("-" * 80)
            
            for user in users:
                print(f"{user.id:<4} {user.name:<20} {user.email:<30} {user.role:<10} {user.is_active:<8}")
        
        db.close()
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error listing users: {e}")
        return False

def test_authentication():
    """Test authentication with created users"""
    print("\n🔐 Testing Authentication...")
    print("=" * 40)
    
    try:
        import requests
        base_url = "http://localhost:8000"
        
        # Test health endpoint first
        try:
            health_response = requests.get(f"{base_url}/api/v1/auth/health", timeout=5)
            if health_response.status_code == 200:
                health_data = health_response.json()
                print("📊 Auth Service Status:")
                print(f"   Status: {health_data.get('status', 'unknown')}")
                print(f"   Security Loaded: {health_data.get('security_loaded', 'unknown')}")
                print(f"   User Model Loaded: {health_data.get('user_model_loaded', 'unknown')}")
            else:
                print(f"⚠️  Health check failed: {health_response.status_code}")
        except requests.exceptions.ConnectionError:
            print("❌ Cannot connect to FastAPI server. Is it running on port 8000?")
            print("   💡 Start your FastAPI server first: uvicorn app.main:app --reload")
            return False
        except ImportError:
            print("❌ requests library not found. Install with: pip install requests")
            return False
        
        # Test login
        test_credentials = [
            {"email": "test@example.com", "password": "testpassword123"},
            {"email": "admin@wealthflow.com", "password": "admin123"}
        ]
        
        for creds in test_credentials:
            try:
                response = requests.post(
                    f"{base_url}/api/v1/auth/token",
                    data={
                        "username": creds["email"],
                        "password": creds["password"]
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=5
                )
                
                if response.status_code == 200:
                    token_data = response.json()
                    print(f"   ✅ Login successful for {creds['email']}")
                    print(f"      Token type: {token_data.get('token_type')}")
                elif response.status_code == 401:
                    print(f"   ❌ Login failed for {creds['email']}: Invalid credentials")
                else:
                    print(f"   ⚠️  Login failed for {creds['email']}: {response.status_code}")
                    try:
                        error_detail = response.json()
                        print(f"      Error: {error_detail}")
                    except:
                        print(f"      Raw response: {response.text}")
                    
            except Exception as e:
                print(f"   ❌ Login test error for {creds['email']}: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Authentication test failed: {e}")
        return False

def check_environment():
    """Check if the environment is set up correctly"""
    print("🔍 Checking Environment...")
    print("=" * 30)
    
    # Check current directory
    current_dir = Path.cwd()
    print(f"📂 Current directory: {current_dir}")
    
    # Check for app directory
    app_dir = current_dir / "app"
    if app_dir.exists():
        print("✅ 'app' directory found")
    else:
        print("❌ 'app' directory not found")
        print("   💡 Make sure you're in the backend directory")
        return False
    
    # Check for key files
    key_files = [
        "app/core/database.py",
        "app/models/user.py", 
        "app/core/security.py"
    ]
    
    missing_files = []
    for file_path in key_files:
        if (current_dir / file_path).exists():
            print(f"✅ {file_path} found")
        else:
            print(f"❌ {file_path} not found")
            missing_files.append(file_path)
    
    if missing_files:
        print(f"\n⚠️  Missing {len(missing_files)} required files")
        return False
    
    # Check Python path
    print(f"🐍 Python path includes: {[p for p in sys.path if 'app' in p or 'backend' in p]}")
    
    return True

def main():
    """Main function"""
    print("🚀 Database Schema Fix and User Creation Tool")
    print("=" * 60)
    
    # Check environment first
    if not check_environment():
        print("\n❌ Environment check failed. Please fix the issues above.")
        sys.exit(1)
    
    print("\nSelect an option:")
    print("1. Fix schema issues and create test users (RECOMMENDED)")
    print("2. Recreate tables from scratch (⚠️  WILL DELETE EXISTING DATA)")
    print("3. Just create test users (if schema is OK)")
    print("4. List existing users")
    print("5. Test authentication")
    print("6. Check environment only")
    
    choice = input("\nEnter choice (1-6): ").strip()
    
    if choice == "1":
        print("\n🔧 Option 1: Fix Schema and Create Users")
        if fix_database_schema():
            create_test_users()
            test_authentication()
    
    elif choice == "2":
        print("\n⚠️  Option 2: Recreate Tables (THIS WILL DELETE ALL DATA)")
        confirm = input("Are you sure? Type 'yes' to continue: ").strip().lower()
        if confirm == "yes":
            if create_tables_fresh():
                create_test_users()
                test_authentication()
        else:
            print("Cancelled.")
    
    elif choice == "3":
        print("\n👤 Option 3: Create Test Users Only")
        create_test_users()
        test_authentication()
    
    elif choice == "4":
        print("\n📋 Option 4: List Users")
        list_users()
    
    elif choice == "5":
        print("\n🔐 Option 5: Test Authentication")
        test_authentication()
    
    elif choice == "6":
        print("\n🔍 Option 6: Environment Check Only")
        check_environment()
    
    else:
        print("Invalid choice.")

if __name__ == "__main__":
    main()