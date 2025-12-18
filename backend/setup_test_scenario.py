#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Complete Medicare+ Test Scenario Setup

This script creates:
1. Elder user
2. Doctor user
3. Relationship between them
4. Sample medications
5. Prescriptions with alarms
6. Test data for all features
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api/v1"

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_step(step_num, message):
    print(f"\n{Colors.BOLD}{Colors.BLUE}Step {step_num}:{Colors.END} {message}")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.END}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.END}")

def print_info(key, value):
    print(f"   {Colors.YELLOW}{key}:{Colors.END} {value}")

# Test data
ELDER_DATA = {
    "email": "elder.test@medicare.com",
    "password": "Elder123!",
    "first_name": "John",
    "last_name": "Doe",
    "phone": "+1234567890",
    "role": "elder"
}

DOCTOR_DATA = {
    "email": "doctor.test@medicare.com",
    "password": "Doctor123!",
    "first_name": "Dr. Sarah",
    "last_name": "Smith",
    "phone": "+0987654321",
    "role": "doctor"
}

TUTOR_DATA = {
    "email": "tutor.test@medicare.com",
    "password": "Tutor123!",
    "first_name": "Mary",
    "last_name": "Johnson",
    "phone": "+1122334455",
    "role": "tutor"
}

ADMIN_DATA = {
    "email": "admin@medicare.com",
    "password": "Admin123!",
    "first_name": "Admin",
    "last_name": "User",
    "phone": "+1000000000",
    "role": "admin"
}

# Medication data
MEDICATIONS = [
    {
        "name_commercial": "Aspirin",
        "name_generic": "Acetylsalicylic acid",
        "form": "tablet",
        "category": "Analgesic",
        "description": "Pain reliever and anti-inflammatory",
        "dosage_info": "81mg daily"
    },
    {
        "name_commercial": "Metformin",
        "name_generic": "Metformin hydrochloride",
        "form": "tablet",
        "category": "Antidiabetic",
        "description": "Used to treat type 2 diabetes",
        "dosage_info": "500mg twice daily"
    },
    {
        "name_commercial": "Lisinopril",
        "name_generic": "Lisinopril",
        "form": "tablet",
        "category": "ACE Inhibitor",
        "description": "Blood pressure medication",
        "dosage_info": "10mg once daily"
    }
]

def main():
    print(f"\n{Colors.BOLD}{'='*60}")
    print("🏥 MEDICARE+ TEST SCENARIO SETUP")
    print(f"{'='*60}{Colors.END}\n")
    
    tokens = {}
    users = {}
    
    # Step 1: Create Elder User
    print_step(1, "Creating Elder User")
    try:
        # Try to register
        response = requests.post(f"{BASE_URL}/auth/register", json=ELDER_DATA)
        if response.status_code == 201:
            users['elder'] = response.json()
            print_success("Elder user created")
            print_info("Name", f"{ELDER_DATA['first_name']} {ELDER_DATA['last_name']}")
            print_info("Email", ELDER_DATA['email'])
            print_info("ID", users['elder']['id'])
        elif response.status_code == 400:
            # User already exists, continue
            print_info("Status", "Elder user already exists")
        
        # Always login to get token
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": ELDER_DATA['email'],
            "password": ELDER_DATA['password']
        })
        if response.status_code == 200:
            data = response.json()
            users['elder'] = data['user']
            tokens['elder'] = data['access_token']
            print_success("Elder logged in successfully")
            print_info("ID", users['elder']['id'])
        else:
            print_error(f"Elder login failed: {response.status_code} - {response.text}")
            return
    except Exception as e:
        print_error(f"Failed to create elder: {e}")
        return
    
    # Step 2: Create Doctor User
    print_step(2, "Creating Doctor User")
    try:
        # Try to register
        response = requests.post(f"{BASE_URL}/auth/register", json=DOCTOR_DATA)
        if response.status_code == 201:
            users['doctor'] = response.json()
            print_success("Doctor user created")
            print_info("Name", f"{DOCTOR_DATA['first_name']} {DOCTOR_DATA['last_name']}")
            print_info("Email", DOCTOR_DATA['email'])
            print_info("ID", users['doctor']['id'])
        elif response.status_code == 400:
            print_info("Status", "Doctor user already exists")
        
        # Always login to get token
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": DOCTOR_DATA['email'],
            "password": DOCTOR_DATA['password']
        })
        if response.status_code == 200:
            data = response.json()
            users['doctor'] = data['user']
            tokens['doctor'] = data['access_token']
            print_success("Doctor logged in successfully")
            print_info("ID", users['doctor']['id'])
        else:
            print_error(f"Doctor login failed: {response.status_code} - {response.text}")
            return
    except Exception as e:
        print_error(f"Failed to create doctor: {e}")
        return
    
    # Step 3: Create Tutor User
    print_step(3, "Creating Tutor User")
    try:
        # Try to register
        response = requests.post(f"{BASE_URL}/auth/register", json=TUTOR_DATA)
        if response.status_code == 201:
            users['tutor'] = response.json()
            print_success("Tutor user created")
            print_info("Name", f"{TUTOR_DATA['first_name']} {TUTOR_DATA['last_name']}")
            print_info("Email", TUTOR_DATA['email'])
            print_info("ID", users['tutor']['id'])
        elif response.status_code == 400:
            print_info("Status", "Tutor user already exists")
        
        # Always login to get token
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": TUTOR_DATA['email'],
            "password": TUTOR_DATA['password']
        })
        if response.status_code == 200:
            data = response.json()
            users['tutor'] = data['user']
            tokens['tutor'] = data['access_token']
            print_success("Tutor logged in successfully")
            print_info("ID", users['tutor']['id'])
        else:
            print_error(f"Tutor login failed: {response.status_code} - {response.text}")
    except Exception as e:
        print_error(f"Failed to create tutor: {e}")
    
    # Step 4: Create Admin User
    print_step(4, "Creating Admin User")
    try:
        # Try to register
        response = requests.post(f"{BASE_URL}/auth/register", json=ADMIN_DATA)
        if response.status_code == 201:
            users['admin'] = response.json()
            print_success("Admin user created")
            print_info("Name", f"{ADMIN_DATA['first_name']} {ADMIN_DATA['last_name']}")
            print_info("Email", ADMIN_DATA['email'])
            print_info("ID", users['admin']['id'])
        elif response.status_code == 400:
            print_info("Status", "Admin user already exists")
        
        # Always login to get token
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": ADMIN_DATA['email'],
            "password": ADMIN_DATA['password']
        })
        if response.status_code == 200:
            data = response.json()
            users['admin'] = data['user']
            tokens['admin'] = data['access_token']
            print_success("Admin logged in successfully")
            print_info("ID", users['admin']['id'])
            print_info("Dashboard", "http://localhost:8000/admin/dashboard.html")
        else:
            print_error(f"Admin login failed: {response.status_code} - {response.text}")
    except Exception as e:
        print_error(f"Failed to create admin: {e}")
    
    # Step 5: Creating Doctor-Elder Relationship
    print_step(4, "Creating Doctor-Elder Relationship")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        relationship_data = {
            "elder_id": users['elder']['id'],
            "caregiver_role": "doctor"
        }
        response = requests.post(
            f"{BASE_URL}/relationships/",
            json=relationship_data,
            headers=headers
        )
        if response.status_code == 200 or response.status_code == 201:
            relationship = response.json()
            print_success("Doctor-Elder relationship created")
            print_info("Relationship ID", relationship['id'])
        else:
            print_error(f"Failed to create relationship: {response.text}")
    except Exception as e:
        print_error(f"Failed to create relationship: {e}")
    
    # Step 5: Create Tutor-Elder Relationship
    print_step(5, "Creating Tutor-Elder Relationship")
    try:
        headers = {"Authorization": f"Bearer {tokens['tutor']}"}
        relationship_data = {
            "elder_id": users['elder']['id'],
            "caregiver_role": "tutor"
        }
        response = requests.post(
            f"{BASE_URL}/relationships/",
            json=relationship_data,
            headers=headers
        )
        if response.status_code == 200 or response.status_code == 201:
            relationship = response.json()
            print_success("Tutor-Elder relationship created")
            print_info("Relationship ID", relationship['id'])
        else:
            print_error(f"Failed to create tutor relationship: {response.text}")
    except Exception as e:
        print_error(f"Failed to create tutor relationship: {e}")
    
    # Step 6: Create Medications
    print_step(6, "Creating Sample Medications")
    medication_ids = []
    headers = {"Authorization": f"Bearer {tokens['doctor']}"}
    
    for med_data in MEDICATIONS:
        try:
            response = requests.post(
                f"{BASE_URL}/medications/",
                json=med_data,
                headers=headers
            )
            if response.status_code == 200 or response.status_code == 201:
                medication = response.json()
                medication_ids.append(medication['id'])
                print_success(f"Created medication: {med_data['name_commercial']}")
                print_info("Medication ID", medication['id'])
            else:
                print_error(f"Failed to create {med_data['name_commercial']}: {response.text}")
        except Exception as e:
            print_error(f"Failed to create medication: {e}")
    
    # Step 7: Create Prescriptions with Alarms
    print_step(7, "Creating Prescriptions with Alarms")
    
    if medication_ids:
        # Prescription 1: Morning medication
        prescription_data = {
            "elder_id": users['elder']['id'],
            "medication_id": medication_ids[0],
            "dosage": "81mg",
            "frequency": "once_daily",
            "duration_days": 90,
            "instructions": "Take in the morning with food",
            "status": "active",
            "alarm_times": ["08:00"]
        }
        
        try:
            response = requests.post(
                f"{BASE_URL}/prescriptions/",
                json=prescription_data,
                headers=headers
            )
            if response.status_code == 200 or response.status_code == 201:
                prescription = response.json()
                print_success("Created morning prescription")
                print_info("Prescription ID", prescription['id'])
                print_info("Alarm Time", "08:00 AM")
            else:
                print_error(f"Failed to create prescription: {response.text}")
        except Exception as e:
            print_error(f"Failed to create prescription: {e}")
        
        # Prescription 2: Twice daily medication
        if len(medication_ids) > 1:
            prescription_data = {
                "elder_id": users['elder']['id'],
                "medication_id": medication_ids[1],
                "dosage": "500mg",
                "frequency": "twice_daily",
                "duration_days": 90,
                "instructions": "Take with meals",
                "status": "active",
                "alarm_times": ["08:00", "20:00"]
            }
            
            try:
                response = requests.post(
                    f"{BASE_URL}/prescriptions/",
                    json=prescription_data,
                    headers=headers
                )
                if response.status_code == 200 or response.status_code == 201:
                    prescription = response.json()
                    print_success("Created twice-daily prescription")
                    print_info("Prescription ID", prescription['id'])
                    print_info("Alarm Times", "08:00 AM, 08:00 PM")
                else:
                    print_error(f"Failed to create prescription: {response.text}")
            except Exception as e:
                print_error(f"Failed to create prescription: {e}")
    
    # Step 8: Create Sample Alert
    print_step(8, "Creating Sample Alert")
    try:
        headers = {"Authorization": f"Bearer {tokens['doctor']}"}
        alert_data = {
            "elder_id": users['elder']['id'],
            "alert_type": "low_adherence",
            "priority": "medium",
            "title": "Medication Adherence Check",
            "message": "Please check medication adherence for this week",
            "recipients": [users['doctor']['id'], users['tutor']['id']]
        }
        response = requests.post(
            f"{BASE_URL}/alerts/",
            json=alert_data,
            headers=headers
        )
        if response.status_code == 200 or response.status_code == 201:
            alert = response.json()
            print_success("Sample alert created")
            print_info("Alert ID", alert['id'])
        else:
            print_error(f"Failed to create alert: {response.text}")
    except Exception as e:
        print_error(f"Failed to create alert: {e}")
    
    # Summary
    print(f"\n{Colors.BOLD}{'='*60}")
    print("✅ TEST SCENARIO SETUP COMPLETE!")
    print(f"{'='*60}{Colors.END}\n")
    
    print(f"{Colors.BOLD}📋 Login Credentials:{Colors.END}\n")
    
    print(f"{Colors.YELLOW}Elder:{Colors.END}")
    print(f"   Email: {ELDER_DATA['email']}")
    print(f"   Password: {ELDER_DATA['password']}")
    print(f"   ID: {users['elder']['id']}\n")
    
    print(f"{Colors.YELLOW}Doctor:{Colors.END}")
    print(f"   Email: {DOCTOR_DATA['email']}")
    print(f"   Password: {DOCTOR_DATA['password']}")
    print(f"   ID: {users['doctor']['id']}\n")
    
    print(f"{Colors.YELLOW}Tutor:{Colors.END}")
    print(f"   Email: {TUTOR_DATA['email']}")
    print(f"   Password: {TUTOR_DATA['password']}")
    print(f"   ID: {users['tutor']['id']}\n")
    
    if 'admin' in users:
        print(f"{Colors.YELLOW}Admin (Web Dashboard):{Colors.END}")
        print(f"   Email: {ADMIN_DATA['email']}")
        print(f"   Password: {ADMIN_DATA['password']}")
        print(f"   ID: {users['admin']['id']}")
        print(f"   Dashboard: {Colors.BOLD}http://localhost:8000/admin/dashboard.html{Colors.END}\n")
    
    print(f"{Colors.BOLD}🎯 Next Steps:{Colors.END}")
    print("1. Login to the mobile app with elder credentials")
    print("2. Check 'Today's Schedule' to see medications")
    print("3. View adherence stats")
    print("4. Login as doctor to view patient data")
    print("5. Login as tutor to manually confirm medications")
    print("6. Login to admin web dashboard for full analytics\n")
    
    print(f"{Colors.BOLD}📊 View Data:{Colors.END}")
    print(f"   python view_database.py\n")
    
    print(f"{Colors.BOLD}🌐 API Docs:{Colors.END}")
    print(f"   http://localhost:8000/docs\n")

if __name__ == "__main__":
    print("\nMake sure the backend is running before executing this script!")
    print("   Command: .\\venv\\Scripts\\python.exe -m uvicorn app.main:app --reload\n")
    
    input("Press Enter to continue or Ctrl+C to cancel...")
    
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Setup cancelled by user{Colors.END}")
    except Exception as e:
        print(f"\n\n{Colors.RED}Error: {e}{Colors.END}")
