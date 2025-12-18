import requests

print("Creating admin user...")
try:
    response = requests.post(
        'http://localhost:8000/api/v1/auth/register',
        json={
            'email': 'admin@medicare.com',
            'password': 'Admin123!',
            'first_name': 'Admin',
            'last_name': 'User',
            'phone': '+1000000000',
            'role': 'admin'
        }
    )
    
    if response.status_code == 201:
        print("SUCCESS! Admin user created.")
    elif response.status_code == 400:
        print("Admin user already exists.")
    else:
        print(f"Status: {response.status_code}")
        print(response.text)
    
    print("\n" + "="*50)
    print("ADMIN WEB DASHBOARD")
    print("="*50)
    print("\nLogin URL:")
    print("http://localhost:8000/admin/login.html")
    print("\nCredentials:")
    print("Email: admin@medicare.com")
    print("Password: Admin123!")
    print("\n" + "="*50)
    
except Exception as e:
    print(f"Error: {e}")
    print("\nMake sure backend is running:")
    print(".\\venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --port 8000")
