#!/usr/bin/env python3
"""
Authentication Service Diagnostic
Run this to check why auth service is returning 503
"""

import os
import sys
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def check_auth_components():
    """Check all authentication service components"""
    print("🔍 Checking Authentication Service Components...")
    print("=" * 60)
    
    issues = []
    
    # 1. Check database dependency
    print("1. Database Dependency:")
    try:
        from core.database import get_db, SessionLocal, engine
        if engine is None:
            print("   ❌ Database engine is None")
            issues.append("Database engine not created")
        elif SessionLocal is None:
            print("   ❌ SessionLocal is None")
            issues.append("SessionLocal not created")
        else:
            print("   ✅ Database dependency available")
    except ImportError as e:
        print(f"   ❌ Cannot import database: {e}")
        issues.append(f"Database import failed: {e}")
    except Exception as e:
        print(f"   ❌ Database error: {e}")
        issues.append(f"Database error: {e}")
    
    # 2. Check User model functions
    print("\n2. User Model Functions:")
    user_functions_loaded = False
    try:
        from models.user import get_user_by_email, create_user_record, get_user_by_id
        print("   ✅ User functions imported from models.user")
        user_functions_loaded = True
    except ImportError:
        try:
            from app.models.user import get_user_by_email, create_user_record, get_user_by_id
            print("   ✅ User functions imported from app.models.user")
            user_functions_loaded = True
        except ImportError as e:
            print(f"   ❌ Cannot import user functions: {e}")
            issues.append(f"User model import failed: {e}")
    
    if not user_functions_loaded:
        print("   ❌ User functions not loaded - this causes 503 error!")
        issues.append("User model functions not available")
    
    # 3. Check Security functions
    print("\n3. Security Functions:")
    security_functions_loaded = False
    try:
        from core.security import authenticate_user, create_access_token, verify_token
        print("   ✅ Security functions imported from core.security")
        security_functions_loaded = True
    except ImportError:
        try:
            from app.core.security import authenticate_user, create_access_token, verify_token
            print("   ✅ Security functions imported from app.core.security")
            security_functions_loaded = True
        except ImportError as e:
            print(f"   ⚠️  Cannot import security module: {e}")
            print("   ℹ️  This is OK - auth.py has fallback functions")
    
    # 4. Test the actual auth imports like in auth.py
    print("\n4. Testing Auth.py Import Pattern:")
    try:
        # Simulate the exact import pattern from auth.py
        user_funcs_ok = False
        try:
            from app.models.user import get_user_by_email, create_user_record, get_user_by_id
            user_funcs_ok = True
            print("   ✅ app.models.user import successful")
        except ImportError:
            try:
                from models.user import get_user_by_email, create_user_record, get_user_by_id
                user_funcs_ok = True
                print("   ✅ models.user import successful")
            except ImportError as e:
                print(f"   ❌ Both user import attempts failed: {e}")
                issues.append("User model import pattern matches auth.py failure")
        
        if not user_funcs_ok:
            print("   ❌ This is why auth.py returns 503!")
            
    except Exception as e:
        print(f"   ❌ Error testing imports: {e}")
        issues.append(f"Import test error: {e}")
    
    # 5. Check file structure
    print("\n5. File Structure Check:")
    files_to_check = [
        "models/user.py",
        "app/models/user.py", 
        "core/security.py",
        "app/core/security.py",
        "core/database.py",
        "app/core/database.py"
    ]
    
    for file_path in files_to_check:
        if os.path.exists(file_path):
            print(f"   ✅ {file_path} exists")
        else:
            print(f"   ❌ {file_path} missing")
    
    # 6. Check if we can import the User model class itself
    print("\n6. User Model Class:")
    try:
        from models.user import User
        print("   ✅ User class imported from models.user")
    except ImportError:
        try:
            from app.models.user import User
            print("   ✅ User class imported from app.models.user")
        except ImportError as e:
            print(f"   ❌ Cannot import User class: {e}")
            issues.append(f"User class import failed: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    if issues:
        print("❌ ISSUES FOUND:")
        for i, issue in enumerate(issues, 1):
            print(f"   {i}. {issue}")
        return False
    else:
        print("✅ All components look good!")
        return True

def create_minimal_user_model():
    """Create a minimal user model if it's missing"""
    print("\n🔧 Creating minimal user model...")
    
    user_model_content = '''"""
Minimal User Model for Authentication
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from core.database import Base, SessionLocal
from typing import Optional

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=True)  # Nullable for Google users
    role = Column(String, default="advisor")
    is_active = Column(Boolean, default=True)
    picture = Column(String, nullable=True)
    email_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

def get_user_by_email(db, email: str) -> Optional[User]:
    """Get user by email"""
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db, user_id: int) -> Optional[User]:
    """Get user by ID"""
    return db.query(User).filter(User.id == user_id).first()

def create_user_record(db, name: str, email: str, hashed_password: str = None, role: str = "advisor", **kwargs):
    """Create a new user record"""
    db_user = User(
        name=name,
        email=email,
        hashed_password=hashed_password,
        role=role,
        picture=kwargs.get('picture'),
        email_verified=kwargs.get('email_verified', False)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
'''
    
    # Try to create in models/ first, then app/models/
    dirs_to_try = ["models", "app/models"]
    
    for dir_path in dirs_to_try:
        try:
            os.makedirs(dir_path, exist_ok=True)
            
            # Create __init__.py if it doesn't exist
            init_file = os.path.join(dir_path, "__init__.py")
            if not os.path.exists(init_file):
                with open(init_file, 'w') as f:
                    f.write("")
            
            # Create user.py
            user_file = os.path.join(dir_path, "user.py")
            with open(user_file, 'w') as f:
                f.write(user_model_content)
            
            print(f"   ✅ Created {user_file}")
            return True
            
        except Exception as e:
            print(f"   ❌ Failed to create in {dir_path}: {e}")
            continue
    
    return False

def main():
    """Main diagnostic function"""
    success = check_auth_components()
    
    if not success:
        print("\n🔧 SUGGESTED FIXES:")
        print("1. The most likely issue is missing User model files")
        print("2. Run this script with --fix to create minimal user model")
        print("3. Make sure your project structure matches one of these:")
        print("   Option A: models/user.py")
        print("   Option B: app/models/user.py")
        print("\n💡 Quick fix command:")
        print("   python auth_diagnostic.py --fix")
    
    return success

if __name__ == "__main__":
    if "--fix" in sys.argv:
        if create_minimal_user_model():
            print("\n🎉 Minimal user model created!")
            print("Now try starting your FastAPI server again.")
        else:
            print("\n❌ Failed to create user model")
    else:
        success = main()
        sys.exit(0 if success else 1)