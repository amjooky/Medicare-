"""
Create relationships between doctors/tutors and elders
"""
from app.database import SessionLocal
from app.models import User, UserRole, Relationship, RelationshipStatus
from datetime import datetime
import uuid

def main():
    db = SessionLocal()
    
    try:
        # Get all doctors
        doctors = db.query(User).filter(User.role == UserRole.DOCTOR).all()
        print("\n=== Available Doctors ===")
        for i, doc in enumerate(doctors, 1):
            print(f"{i}. {doc.first_name} {doc.last_name} ({doc.email}) - ID: {doc.id}")
        
        # Get all elders
        elders = db.query(User).filter(User.role == UserRole.ELDER).all()
        print("\n=== Available Elders ===")
        for i, elder in enumerate(elders, 1):
            print(f"{i}. {elder.first_name} {elder.last_name} ({elder.email}) - ID: {elder.id}")
        
        # Get all existing relationships
        relationships = db.query(Relationship).all()
        print("\n=== Existing Relationships ===")
        if relationships:
            for rel in relationships:
                caregiver = db.query(User).filter(User.id == rel.caregiver_id).first()
                elder = db.query(User).filter(User.id == rel.elder_id).first()
                print(f"  {caregiver.first_name} {caregiver.last_name} ({rel.caregiver_role}) -> {elder.first_name} {elder.last_name} [{rel.status}]")
        else:
            print("  No relationships yet")
        
        print("\n" + "="*60)
        choice = input("\nDo you want to create a new relationship? (y/n): ").strip().lower()
        
        if choice == 'y':
            # Select doctor
            doc_idx = int(input(f"\nSelect doctor (1-{len(doctors)}): ")) - 1
            selected_doctor = doctors[doc_idx]
            
            # Select elder
            elder_idx = int(input(f"Select elder (1-{len(elders)}): ")) - 1
            selected_elder = elders[elder_idx]
            
            # Check if relationship already exists
            existing = db.query(Relationship).filter(
                Relationship.caregiver_id == selected_doctor.id,
                Relationship.elder_id == selected_elder.id
            ).first()
            
            if existing:
                print(f"\n⚠️  Relationship already exists with status: {existing.status}")
                if existing.status != RelationshipStatus.ACTIVE:
                    update = input("Do you want to reactivate it? (y/n): ").strip().lower()
                    if update == 'y':
                        existing.status = RelationshipStatus.ACTIVE
                        db.commit()
                        print("✅ Relationship reactivated!")
            else:
                # Create new relationship
                new_rel = Relationship(
                    elder_id=selected_elder.id,
                    caregiver_id=selected_doctor.id,
                    caregiver_role=selected_doctor.role.value,
                    status=RelationshipStatus.ACTIVE,
                    established_at=datetime.utcnow()
                )
                
                db.add(new_rel)
                db.commit()
                db.refresh(new_rel)
                
                print(f"\n✅ Successfully created relationship!")
                print(f"   Doctor: {selected_doctor.first_name} {selected_doctor.last_name}")
                print(f"   Elder: {selected_elder.first_name} {selected_elder.last_name}")
                print(f"   Relationship ID: {new_rel.id}")
                print(f"\nNow the doctor can:")
                print(f"  - Create prescriptions for this elder")
                print(f"  - Create alarms for this elder")
                print(f"  - View this elder's adherence statistics")
        
        # Show API example
        print("\n" + "="*60)
        print("\n📋 API Example (using curl):")
        if doctors and elders:
            print(f"""
curl -X POST http://localhost:8000/api/v1/relationships/ \\
  -H "Authorization: Bearer YOUR_DOCTOR_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{{
    "elder_id": "{elders[0].id}",
    "caregiver_id": "{doctors[0].id}",
    "caregiver_role": "doctor"
  }}'
""")
        
        print("\n📋 What happens after creating a relationship:")
        print("  1. Doctor can now see this elder in their patient list")
        print("  2. Doctor can create prescriptions via POST /api/v1/prescriptions/")
        print("  3. Doctor can create alarms via POST /api/v1/alarms/")
        print("  4. Elder receives alarms and can acknowledge them")
        print("  5. Doctor/Tutor can monitor adherence via GET /api/v1/analytics/adherence/{elder_id}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
