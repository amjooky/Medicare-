#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Dashboard Data Seeding Script
Creates realistic test data for admin dashboard visualization
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()
BASE_URL = "http://localhost:8000/api/v1"

class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_step(message):
    print(f"\n{Colors.BOLD}{Colors.BLUE}▶ {message}{Colors.END}")

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.END}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.END}")

def create_user(role, count=1):
    """Create multiple users of given role"""
    users = []
    for i in range(count):
        email = f"{role}{i+1}@test.medicare.com"
        data = {
            "email": email,
            "password": "Test123!",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "phone": fake.phone_number()[:15],
            "role": role
        }
        
        try:
            # Register
            response = requests.post(f"{BASE_URL}/auth/register", json=data)
            
            # Login to get token
            login_resp = requests.post(f"{BASE_URL}/auth/login", json={
                "email": email,
                "password": "Test123!"
            })
            
            if login_resp.status_code == 200:
                login_data = login_resp.json()
                users.append({
                    'user': login_data['user'],
                    'token': login_data['access_token']
                })
        except:
            pass
    
    return users

def create_relationships(doctors, tutors, elders):
    """Create relationships between caregivers and elders"""
    created = 0
    
    # Each elder gets 1-2 doctors and 1 tutor
    for elder_data in elders:
        elder_id = elder_data['user']['id']
        
        # Assign doctor
        doctor = random.choice(doctors)
        headers = {"Authorization": f"Bearer {doctor['token']}"}
        try:
            response = requests.post(
                f"{BASE_URL}/relationships/",
                json={"elder_id": elder_id, "caregiver_role": "doctor"},
                headers=headers
            )
            if response.status_code in [200, 201]:
                created += 1
        except:
            pass
        
        # Assign tutor
        tutor = random.choice(tutors)
        headers = {"Authorization": f"Bearer {tutor['token']}"}
        try:
            response = requests.post(
                f"{BASE_URL}/relationships/",
                json={"elder_id": elder_id, "caregiver_role": "tutor"},
                headers=headers
            )
            if response.status_code in [200, 201]:
                created += 1
        except:
            pass
    
    return created

def create_medications(doctor_token):
    """Create sample medications"""
    medications = [
        {"name_commercial": "Aspirin", "name_generic": "Acetylsalicylic acid", "form": "tablet", "category": "Analgesic"},
        {"name_commercial": "Metformin", "name_generic": "Metformin HCl", "form": "tablet", "category": "Antidiabetic"},
        {"name_commercial": "Lisinopril", "name_generic": "Lisinopril", "form": "tablet", "category": "ACE Inhibitor"},
        {"name_commercial": "Atorvastatin", "name_generic": "Atorvastatin", "form": "tablet", "category": "Statin"},
        {"name_commercial": "Levothyroxine", "name_generic": "Levothyroxine", "form": "tablet", "category": "Thyroid"},
        {"name_commercial": "Amlodipine", "name_generic": "Amlodipine", "form": "tablet", "category": "Calcium Channel Blocker"},
    ]
    
    headers = {"Authorization": f"Bearer {doctor_token}"}
    med_ids = []
    
    for med in medications:
        try:
            response = requests.post(f"{BASE_URL}/medications/", json=med, headers=headers)
            if response.status_code in [200, 201]:
                med_ids.append(response.json()['id'])
        except:
            pass
    
    return med_ids

def create_prescriptions(doctors, elders, med_ids):
    """Create prescriptions with alarms"""
    created = 0
    
    for elder_data in elders:
        elder_id = elder_data['user']['id']
        doctor = random.choice(doctors)
        headers = {"Authorization": f"Bearer {doctor['token']}"}
        
        # Create 2-4 prescriptions per elder
        num_prescriptions = random.randint(2, 4)
        for _ in range(num_prescriptions):
            if not med_ids:
                continue
                
            times = ["08:00", "12:00", "18:00", "22:00"]
            alarm_times = random.sample(times, random.randint(1, 3))
            
            prescription_data = {
                "elder_id": elder_id,
                "medication_id": random.choice(med_ids),
                "dosage": f"{random.choice([50, 100, 250, 500])}mg",
                "frequency": random.choice(["once_daily", "twice_daily", "three_times_daily"]),
                "duration_days": random.randint(30, 180),
                "instructions": "Take with food",
                "status": "active",
                "alarm_times": alarm_times
            }
            
            try:
                response = requests.post(
                    f"{BASE_URL}/prescriptions/",
                    json=prescription_data,
                    headers=headers
                )
                if response.status_code in [200, 201]:
                    created += 1
            except:
                pass
    
    return created

def create_alarm_instances(elders):
    """Create historical alarm instances for adherence stats"""
    created = 0
    
    for elder_data in elders:
        elder_id = elder_data['user']['id']
        token = elder_data['token']
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get elder's alarms
        try:
            response = requests.get(f"{BASE_URL}/alarms/", headers=headers)
            if response.status_code != 200:
                continue
                
            alarms = response.json()
            
            # Create instances for last 30 days
            for days_ago in range(30):
                date = datetime.now() - timedelta(days=days_ago)
                
                for alarm in alarms[:3]:  # Limit to first 3 alarms
                    instance_data = {
                        "alarm_id": alarm['id'],
                        "elder_id": elder_id,
                        "scheduled_at": date.replace(
                            hour=int(alarm['time'].split(':')[0]),
                            minute=int(alarm['time'].split(':')[1])
                        ).isoformat(),
                        "status": random.choices(
                            ["acknowledged", "missed", "skipped", "scheduled"],
                            weights=[70, 15, 10, 5]
                        )[0]
                    }
                    
                    try:
                        response = requests.post(
                            f"{BASE_URL}/alarm-instances/",
                            json=instance_data,
                            headers=headers
                        )
                        if response.status_code in [200, 201]:
                            created += 1
                    except:
                        pass
        except:
            pass
    
    return created

def create_alerts(doctors, tutors, elders):
    """Create sample alerts"""
    created = 0
    alert_types = ["missed_dose", "low_adherence", "side_effect", "custom"]
    priorities = ["low", "medium", "high", "urgent"]
    
    for elder_data in elders:
        elder_id = elder_data['user']['id']
        
        # Create 1-3 alerts per elder
        num_alerts = random.randint(1, 3)
        for _ in range(num_alerts):
            caregiver = random.choice(doctors + tutors)
            headers = {"Authorization": f"Bearer {caregiver['token']}"}
            
            alert_data = {
                "elder_id": elder_id,
                "alert_type": random.choice(alert_types),
                "priority": random.choice(priorities),
                "title": f"Alert: {fake.sentence(nb_words=4)}",
                "message": fake.text(max_nb_chars=100),
                "recipients": [caregiver['user']['id']]
            }
            
            try:
                response = requests.post(
                    f"{BASE_URL}/alerts/",
                    json=alert_data,
                    headers=headers
                )
                if response.status_code in [200, 201]:
                    created += 1
            except:
                pass
    
    return created

def main():
    print(f"\n{Colors.BOLD}{'='*60}")
    print("🌱 SEEDING DASHBOARD DATA")
    print(f"{'='*60}{Colors.END}\n")
    
    print_step("Creating Users...")
    doctors = create_user("doctor", 5)
    print_success(f"Created {len(doctors)} doctors")
    
    tutors = create_user("tutor", 5)
    print_success(f"Created {len(tutors)} tutors")
    
    elders = create_user("elder", 20)
    print_success(f"Created {len(elders)} elders")
    
    if not (doctors and tutors and elders):
        print_error("Failed to create base users")
        return
    
    print_step("Creating Relationships...")
    rel_count = create_relationships(doctors, tutors, elders)
    print_success(f"Created {rel_count} relationships")
    
    print_step("Creating Medications...")
    med_ids = create_medications(doctors[0]['token'])
    print_success(f"Created {len(med_ids)} medications")
    
    print_step("Creating Prescriptions with Alarms...")
    pres_count = create_prescriptions(doctors, elders, med_ids)
    print_success(f"Created {pres_count} prescriptions")
    
    print_step("Creating Historical Alarm Instances...")
    print("This may take a moment...")
    instance_count = create_alarm_instances(elders)
    print_success(f"Created {instance_count} alarm instances")
    
    print_step("Creating Alerts...")
    alert_count = create_alerts(doctors, tutors, elders)
    print_success(f"Created {alert_count} alerts")
    
    print(f"\n{Colors.BOLD}{'='*60}")
    print("✅ DATA SEEDING COMPLETE!")
    print(f"{'='*60}{Colors.END}\n")
    
    print(f"{Colors.BOLD}📊 Summary:{Colors.END}")
    print(f"   Doctors: {len(doctors)}")
    print(f"   Tutors: {len(tutors)}")
    print(f"   Elders: {len(elders)}")
    print(f"   Relationships: {rel_count}")
    print(f"   Medications: {len(med_ids)}")
    print(f"   Prescriptions: {pres_count}")
    print(f"   Alarm Instances: {instance_count}")
    print(f"   Alerts: {alert_count}\n")
    
    print(f"{Colors.BOLD}🌐 View Dashboard:{Colors.END}")
    print(f"   http://localhost:8080\n")
    print(f"{Colors.YELLOW}   Login: admin@medicare.com / Admin123!{Colors.END}\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Seeding cancelled by user{Colors.END}")
    except Exception as e:
        print(f"\n\n{Colors.RED}Error: {e}{Colors.END}")
        import traceback
        traceback.print_exc()
