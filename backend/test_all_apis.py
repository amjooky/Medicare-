"""Comprehensive API Testing Script for VoiceCare Backend"""
import requests
import json
from datetime import date, datetime

BASE_URL = "http://localhost:8000"
session = requests.Session()

# Test results tracking
passed = []
failed = []

def test(name, func):
    """Test wrapper"""
    print(f"\n{'='*60}")
    print(f"Testing: {name}")
    print('='*60)
    try:
        func()
        passed.append(name)
        print(f"✅ PASSED: {name}")
    except Exception as e:
        failed.append((name, str(e)))
        print(f"❌ FAILED: {name}")
        print(f"   Error: {e}")

def print_response(response):
    """Pretty print response"""
    print(f"Status: {response.status_code}")
    try:
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        return data
    except:
        print(f"Response: {response.text}")
        return None

# Global variables for testing
tokens = {}
user_ids = {}
relationship_id = None
prescription_id = None
alarm_id = None

# ============================================
# 1. AUTHENTICATION TESTS
# ============================================

def test_register_doctor():
    """Test doctor registration"""
    data = {
        "email": "testdoctor@test.com",
        "password": "TestPassword123!",
        "role": "doctor",
        "first_name": "Test",
        "last_name": "Doctor"
    }
    response = session.post(f"{BASE_URL}/api/v1/auth/register", json=data)
    result = print_response(response)
    assert response.status_code == 201
    user_ids['doctor'] = result['id']

def test_register_elder():
    """Test elder registration"""
    data = {
        "email": "testelder@test.com",
        "password": "TestPassword123!",
        "role": "elder",
        "first_name": "Test",
        "last_name": "Elder"
    }
    response = session.post(f"{BASE_URL}/api/v1/auth/register", json=data)
    result = print_response(response)
    assert response.status_code == 201
    user_ids['elder'] = result['id']

def test_register_tutor():
    """Test tutor registration"""
    data = {
        "email": "testtutor@test.com",
        "password": "TestPassword123!",
        "role": "tutor",
        "first_name": "Test",
        "last_name": "Tutor"
    }
    response = session.post(f"{BASE_URL}/api/v1/auth/register", json=data)
    result = print_response(response)
    assert response.status_code == 201
    user_ids['tutor'] = result['id']

def test_login_doctor():
    """Test doctor login"""
    data = {
        "email": "testdoctor@test.com",
        "password": "TestPassword123!"
    }
    response = session.post(f"{BASE_URL}/api/v1/auth/login", json=data)
    result = print_response(response)
    assert response.status_code == 200
    assert 'access_token' in result
    tokens['doctor'] = result['access_token']
    tokens['doctor_refresh'] = result['refresh_token']

def test_login_elder():
    """Test elder login"""
    data = {
        "email": "testelder@test.com",
        "password": "TestPassword123!"
    }
    response = session.post(f"{BASE_URL}/api/v1/auth/login", json=data)
    result = print_response(response)
    assert response.status_code == 200
    tokens['elder'] = result['access_token']

def test_get_current_user():
    """Test getting current user info"""
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    response = session.get(f"{BASE_URL}/api/v1/auth/me", headers=headers)
    result = print_response(response)
    assert response.status_code == 200
    assert result['email'] == "testdoctor@test.com"

# ============================================
# 2. USER MANAGEMENT TESTS
# ============================================

def test_list_users():
    """Test listing users (admin only - should fail)"""
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    response = session.get(f"{BASE_URL}/api/v1/users", headers=headers)
    print_response(response)
    # Expected to fail if not admin

def test_get_user_profile():
    """Test getting user profile"""
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    response = session.get(f"{BASE_URL}/api/v1/users/{user_ids['doctor']}", headers=headers)
    result = print_response(response)
    assert response.status_code == 200

# ============================================
# 3. RELATIONSHIP TESTS
# ============================================

def test_create_relationship():
    """Test creating doctor-elder relationship"""
    global relationship_id
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    data = {
        "elder_id": user_ids['elder'],
        "caregiver_role": "doctor"
    }
    response = session.post(f"{BASE_URL}/api/v1/relationships", json=data, headers=headers)
    result = print_response(response)
    assert response.status_code == 201
    relationship_id = result['id']

def test_list_relationships():
    """Test listing relationships"""
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    response = session.get(f"{BASE_URL}/api/v1/relationships", headers=headers)
    result = print_response(response)
    assert response.status_code == 200

def test_accept_relationship():
    """Test accepting relationship (as elder)"""
    headers = {"Authorization": f"Bearer {tokens['elder']}"}
    response = session.post(
        f"{BASE_URL}/api/v1/relationships/{relationship_id}/accept",
        headers=headers
    )
    result = print_response(response)
    assert response.status_code == 200

# ============================================
# 4. PRESCRIPTION TESTS
# ============================================

def test_create_prescription():
    """Test creating prescription"""
    global prescription_id
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    data = {
        "elder_id": user_ids['elder'],
        "medicine_name": "Aspirin",
        "dosage": "100mg",
        "instructions": "Take with food",
        "start_date": str(date.today()),
        "frequency_type": "daily",
        "frequency_config": {"times_per_day": 2, "times": ["08:00", "20:00"]}
    }
    response = session.post(f"{BASE_URL}/api/v1/prescriptions", json=data, headers=headers)
    result = print_response(response)
    assert response.status_code == 201
    prescription_id = result['id']

def test_list_prescriptions():
    """Test listing prescriptions"""
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    response = session.get(f"{BASE_URL}/api/v1/prescriptions", headers=headers)
    result = print_response(response)
    assert response.status_code == 200

def test_get_prescription():
    """Test getting specific prescription"""
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    response = session.get(f"{BASE_URL}/api/v1/prescriptions/{prescription_id}", headers=headers)
    result = print_response(response)
    assert response.status_code == 200

# ============================================
# 5. ALARM TESTS
# ============================================

def test_create_alarm():
    """Test creating alarm"""
    global alarm_id
    headers = {"Authorization": f"Bearer {tokens['elder']}"}
    data = {
        "elder_id": user_ids['elder'],
        "label": "Morning Medication",
        "time": "08:00:00",
        "recurrence_rule": {"days": ["monday", "tuesday", "wednesday", "thursday", "friday"]},
        "creator_role": "elder"
    }
    response = session.post(f"{BASE_URL}/api/v1/alarms", json=data, headers=headers)
    result = print_response(response)
    assert response.status_code == 201
    alarm_id = result['id']

def test_list_alarms():
    """Test listing alarms"""
    headers = {"Authorization": f"Bearer {tokens['elder']}"}
    response = session.get(f"{BASE_URL}/api/v1/alarms", headers=headers)
    result = print_response(response)
    assert response.status_code == 200

def test_get_alarm():
    """Test getting specific alarm"""
    headers = {"Authorization": f"Bearer {tokens['elder']}"}
    response = session.get(f"{BASE_URL}/api/v1/alarms/{alarm_id}", headers=headers)
    result = print_response(response)
    assert response.status_code == 200

# ============================================
# MAIN TEST RUNNER
# ============================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 VoiceCare API Test Suite")
    print("="*60)
    
    # Authentication Tests
    print("\n\n📝 AUTHENTICATION TESTS")
    test("Register Doctor", test_register_doctor)
    test("Register Elder", test_register_elder)
    test("Register Tutor", test_register_tutor)
    test("Login Doctor", test_login_doctor)
    test("Login Elder", test_login_elder)
    test("Get Current User", test_get_current_user)
    
    # User Management Tests
    print("\n\n👤 USER MANAGEMENT TESTS")
    test("List Users", test_list_users)
    test("Get User Profile", test_get_user_profile)
    
    # Relationship Tests
    print("\n\n🤝 RELATIONSHIP TESTS")
    test("Create Relationship", test_create_relationship)
    test("List Relationships", test_list_relationships)
    test("Accept Relationship", test_accept_relationship)
    
    # Prescription Tests
    print("\n\n💊 PRESCRIPTION TESTS")
    test("Create Prescription", test_create_prescription)
    test("List Prescriptions", test_list_prescriptions)
    test("Get Prescription", test_get_prescription)
    
    # Alarm Tests
    print("\n\n⏰ ALARM TESTS")
    test("Create Alarm", test_create_alarm)
    test("List Alarms", test_list_alarms)
    test("Get Alarm", test_get_alarm)
    
    # Summary
    print("\n\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    print(f"✅ Passed: {len(passed)}/{len(passed) + len(failed)}")
    print(f"❌ Failed: {len(failed)}/{len(passed) + len(failed)}")
    
    if failed:
        print("\n❌ Failed Tests:")
        for name, error in failed:
            print(f"  - {name}")
            print(f"    {error}")
    
    print("\n" + "="*60)
