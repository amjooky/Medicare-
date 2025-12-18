# Create MySQL DB
mysql -u root -e "CREATE DATABASE IF NOT EXISTS voicecare_db; CREATE USER IF NOT EXISTS 'voicecare'@'localhost' IDENTIFIED BY 'voicecare123'; GRANT ALL ON voicecare_db.* TO 'voicecare'@'localhost'; FLUSH PRIVILEGES;"

# Run migration
python migrate_to_mysql.py

# Update .env
Copy-Item .env.example .env

Write-Host "Setup complete!"
