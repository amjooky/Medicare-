"""Debug script to test database and models"""
import sys
import traceback
from sqlalchemy import inspect

print("=" * 60)
print("🔍 VoiceCare Backend Debug Test")
print("=" * 60)

# Test 1: Import models
print("\n[1/6] Testing model imports...")
try:
    from app.models import User, UserRole, UserStatus
    print("✅ Models imported successfully")
except Exception as e:
    print(f"❌ Model import failed: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 2: Database connection
print("\n[2/6] Testing database connection...")
try:
    from app.database import engine, SessionLocal, Base
    print("✅ Database connection established")
except Exception as e:
    print(f"❌ Database connection failed: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 3: Check existing tables
print("\n[3/6] Checking database tables...")
try:
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"✅ Found {len(tables)} tables: {', '.join(tables)}")
except Exception as e:
    print(f"❌ Table inspection failed: {e}")
    traceback.print_exc()

# Test 4: Test session creation
print("\n[4/6] Testing database session...")
try:
    db = SessionLocal()
    print("✅ Database session created")
except Exception as e:
    print(f"❌ Session creation failed: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 5: Test password hashing
print("\n[5/6] Testing password hashing...")
try:
    from app.auth import hash_password, verify_password
    test_password = "TestPassword123!"
    hashed = hash_password(test_password)
    verified = verify_password(test_password, hashed)
    if verified:
        print("✅ Password hashing works correctly")
    else:
        print("❌ Password verification failed")
except Exception as e:
    print(f"❌ Password hashing failed: {e}")
    traceback.print_exc()

# Test 6: Try creating a user
print("\n[6/6] Testing user creation...")
try:
    # Check if user already exists
    existing = db.query(User).filter(User.email == "test@example.com").first()
    if existing:
        print(f"ℹ️  Test user already exists (ID: {existing.id})")
        print(f"   Email: {existing.email}")
        print(f"   Role: {existing.role}")
        print(f"   Name: {existing.first_name} {existing.last_name}")
    else:
        new_user = User(
            email="test@example.com",
            password_hash=hash_password("TestPassword123!"),
            role=UserRole.DOCTOR,
            first_name="Test",
            last_name="User",
            status=UserStatus.ACTIVE
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        print("✅ User created successfully!")
        print(f"   ID: {new_user.id}")
        print(f"   Email: {new_user.email}")
        print(f"   Role: {new_user.role}")
        print(f"   Name: {new_user.first_name} {new_user.last_name}")
except Exception as e:
    print(f"❌ User creation failed: {e}")
    traceback.print_exc()
    db.rollback()
finally:
    db.close()

print("\n" + "=" * 60)
print("Debug test completed!")
print("=" * 60)
