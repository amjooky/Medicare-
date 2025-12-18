import sys
import os

# Add current directory to path to ensure we can import 'app'
sys.path.append(os.getcwd())

try:
    print("🔍 Reading configuration...")
    from app.config import get_settings
    from sqlalchemy import create_engine, text

    settings = get_settings()
    url = settings.database_url
    
    # Create a masked version of the URL for display
    safe_url = url
    if "@" in url:
        # Split user:pass@host
        credentials, host_part = url.split("@")
        if ":" in credentials:
             # Mask the password
             user = credentials.split(":")[0]
             # Handle schema if present (e.g. mysql+pymysql://)
             if "//" in user:
                 schema, user = user.split("//")
                 safe_url = f"{schema}//{user}:****@{host_part}"
             else:
                 safe_url = f"{user}:****@{host_part}"

    print(f"⚙️  Configured URL: {safe_url}")
    
    print("\n⏳ Attempting to connect to database...")
    engine = create_engine(url)
    with engine.connect() as conn:
        # Execute simple query to get current database name
        result = conn.execute(text("SELECT DATABASE()"))
        db_name = result.fetchone()[0]
        print(f"✅ SUCCESS! Connected to database: '{db_name}'")
        
        # Optional: Check tables
        result = conn.execute(text("SHOW TABLES"))
        tables = [row[0] for row in result.fetchall()]
        print(f"📚 Found {len(tables)} tables: {', '.join(tables[:5])}...")

except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("Make sure you are running this from the 'backend' directory (where requirements.txt is).")
except Exception as e:
    print(f"\n❌ CONNECTION FAILED: {e}")
    print("\nPossible causes:")
    print("1. Wrong password or username")
    print("2. Database server is down")
    print("3. Firewall blocking port 3306")
    print("4. Missing drivers (did you install pymysql?)")
