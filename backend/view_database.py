import sqlite3

# Connect to database
conn = sqlite3.connect('voicecare.db')
cursor = conn.cursor()

print("="*60)
print("📊 MEDICARE+ DATABASE VIEWER")
print("="*60)

# List all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("\n📋 Available Tables:")
for table in tables:
    print(f"  - {table[0]}")

# Count records in each table
print("\n📊 Record Counts:")
for table in tables:
    table_name = table[0]
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"  {table_name:25} {count:>6} records")
    except:
        print(f"  {table_name:25} Error")

# Show some sample data
print("\n" + "="*60)
print("👥 USERS (First 5):")
print("="*60)
cursor.execute("SELECT id, email, first_name, last_name, role FROM users LIMIT 5")
users = cursor.fetchall()
if users:
    print(f"{'ID':<40} {'Email':<30} {'Name':<25} {'Role':<10}")
    print("-"*105)
    for user in users:
        name = f"{user[2] or ''} {user[3] or ''}".strip() or 'N/A'
        print(f"{user[0]:<40} {user[1]:<30} {name:<25} {user[4]:<10}")
else:
    print("  No users found")

print("\n" + "="*60)
print("💊 MEDICATIONS (First 10):")
print("="*60)
cursor.execute("SELECT id, name_commercial, name_generic, form FROM medications LIMIT 10")
meds = cursor.fetchall()
if meds:
    print(f"{'ID':<40} {'Commercial Name':<30} {'Generic Name':<30} {'Form':<15}")
    print("-"*115)
    for med in meds:
        id_str = str(med[0])[:38]
        comm = str(med[1] or '')[:28]
        gen = str(med[2] or '')[:28]
        form = str(med[3] or '')[:13]
        print(f"{id_str:<40} {comm:<30} {gen:<30} {form:<15}")
else:
    print("  No medications found")

print("\n" + "="*60)
print("📋 PRESCRIPTIONS:")
print("="*60)
cursor.execute("SELECT COUNT(*) FROM prescriptions")
total = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM prescriptions WHERE status='active'")
active = cursor.fetchone()[0]
print(f"  Total: {total}")
print(f"  Active: {active}")

print("\n" + "="*60)
print("⏰ ALARMS:")
print("="*60)
cursor.execute("SELECT id, elder_id, prescription_id FROM alarms LIMIT 5")
alarms = cursor.fetchall()
if alarms:
    print(f"{'ID':<40} {'Elder ID':<40} {'Prescription ID':<40}")
    print("-"*120)
    for alarm in alarms:
        print(f"{str(alarm[0])[:38]:<40} {str(alarm[1] or 'N/A')[:38]:<40} {str(alarm[2] or 'N/A')[:38]:<40}")
else:
    print("  No alarms found")

print("\n" + "="*60)
print("✅ Done!")
print("="*60)

conn.close()
