import sqlite3
import pymysql
import json
from datetime import datetime

# Connect to SQLite
sqlite_conn = sqlite3.connect('voicecare.db')
sqlite_cursor = sqlite_conn.cursor()

# Get all tables
sqlite_cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row[0] for row in sqlite_cursor.fetchall()]

# Connect to MySQL
mysql_conn = pymysql.connect(
    host='localhost',
    user='voicecare',
    password='voicecare123',
    database='voicecare_db'
)
mysql_cursor = mysql_conn.cursor()

# Migrate each table
for table in tables:
    print(f"Migrating {table}...")
    
    # Get schema
    sqlite_cursor.execute(f"PRAGMA table_info({table});")
    columns = sqlite_cursor.fetchall()
    
    # Get all data
    sqlite_cursor.execute(f"SELECT * FROM {table};")
    data = sqlite_cursor.fetchall()
    
    # Insert data
    if data:
        col_names = [col[1] for col in columns]
        placeholders = ', '.join(['%s'] * len(col_names))
        insert_sql = f"INSERT INTO {table} ({', '.join(col_names)}) VALUES ({placeholders})"
        
        for row in data:
            mysql_cursor.execute(insert_sql, row)
    
    mysql_conn.commit()
    print(f"✓ {table} migrated ({len(data)} rows)")

sqlite_conn.close()
mysql_conn.close()
print("\n✓ Migration complete!")
