"""Test User Query Directly"""
from app.database import SessionLocal
from app.models import User
import traceback

db = SessionLocal()

try:
    print("Testing User query...")
    user = db.query(User).filter(User.email == "testdoctor@test.com").first()
    
    if user:
        print(f"✅ User found: {user.id}")
        print(f"   Email: {user.email}")
        print(f"   Role: {user.role}")
        
        # Try accessing relationships
        print("\nTrying to access relationships...")
        try:
            print(f"   Alarms as elder: {len(user.alarms_as_elder)}")
        except Exception as e:
            print(f"   ❌ alarms_as_elder error: {e}")
            
        try:
            print(f"   Alarms as creator: {len(user.alarms_as_creator)}")
        except Exception as e:
            print(f"   ❌ alarms_as_creator error: {e}")
            
        try:
            print(f"   Alarm instances: {len(user.alarm_instances)}")
        except Exception as e:
            print(f"   ❌ alarm_instances error: {e}")
            traceback.print_exc()
    else:
        print("❌ User not found")
        
except Exception as e:
    print(f"❌ Query failed: {e}")
    traceback.print_exc()
finally:
    db.close()
