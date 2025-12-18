"""
Quick script to set up ACTIVE relationships between doctors and elders
"""
from app.database import SessionLocal
from app.models import User, UserRole, Relationship, RelationshipStatus
from datetime import datetime

def setup_relationships():
    db = SessionLocal()
    
    try:
        # Get test users
        doctor = db.query(User).filter(User.email == "doctor.test@medicare.com").first()
        elder = db.query(User).filter(User.email == "elder.test@medicare.com").first()
        tutor = db.query(User).filter(User.email == "tutor.test@medicare.com").first()
        
        if not doctor or not elder:
            print("❌ Test users not found. Please run setup_test_scenario.py first.")
            return
        
        print(f"✅ Found doctor: {doctor.first_name} {doctor.last_name}")
        print(f"✅ Found elder: {elder.first_name} {elder.last_name}")
        
        # Check and activate doctor-elder relationship
        doc_rel = db.query(Relationship).filter(
            Relationship.caregiver_id == doctor.id,
            Relationship.elder_id == elder.id
        ).first()
        
        if doc_rel:
            if doc_rel.status != RelationshipStatus.ACTIVE:
                doc_rel.status = RelationshipStatus.ACTIVE
                doc_rel.established_at = datetime.utcnow()
                print(f"✅ Activated doctor-elder relationship")
            else:
                print(f"ℹ️  Doctor-elder relationship already active")
        else:
            doc_rel = Relationship(
                elder_id=elder.id,
                caregiver_id=doctor.id,
                caregiver_role="doctor",
                status=RelationshipStatus.ACTIVE,
                established_at=datetime.utcnow()
            )
            db.add(doc_rel)
            print(f"✅ Created new doctor-elder relationship")
        
        # Check and activate tutor-elder relationship if tutor exists
        if tutor:
            print(f"✅ Found tutor: {tutor.first_name} {tutor.last_name}")
            tutor_rel = db.query(Relationship).filter(
                Relationship.caregiver_id == tutor.id,
                Relationship.elder_id == elder.id
            ).first()
            
            if tutor_rel:
                if tutor_rel.status != RelationshipStatus.ACTIVE:
                    tutor_rel.status = RelationshipStatus.ACTIVE
                    tutor_rel.established_at = datetime.utcnow()
                    print(f"✅ Activated tutor-elder relationship")
                else:
                    print(f"ℹ️  Tutor-elder relationship already active")
            else:
                tutor_rel = Relationship(
                    elder_id=elder.id,
                    caregiver_id=tutor.id,
                    caregiver_role="tutor",
                    status=RelationshipStatus.ACTIVE,
                    established_at=datetime.utcnow()
                )
                db.add(tutor_rel)
                print(f"✅ Created new tutor-elder relationship")
        
        db.commit()
        
        print("\n" + "="*60)
        print("🎉 Relationships setup complete!")
        print("\nActive relationships:")
        print(f"  • Dr. {doctor.first_name} {doctor.last_name} → {elder.first_name} {elder.last_name}")
        if tutor:
            print(f"  • {tutor.first_name} {tutor.last_name} (Tutor) → {elder.first_name} {elder.last_name}")
        
        print("\n📋 Next steps:")
        print(f"  1. Login as doctor: {doctor.email}")
        print(f"  2. Create prescription for elder: {elder.email}")
        print(f"  3. Create alarm for elder")
        print(f"  4. Login as elder to see alarms")
        print(f"  5. Acknowledge alarms")
        print(f"  6. View adherence statistics")
        
        print("\n🔗 API URLs:")
        print(f"  Doctor ID: {doctor.id}")
        print(f"  Elder ID: {elder.id}")
        print(f"  Backend: http://localhost:8000")
        print(f"  Admin Dashboard: http://localhost:5173")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    setup_relationships()
