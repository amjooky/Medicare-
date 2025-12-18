# VoiceCare API Quick Test Script

$BASE_URL = "http://localhost:8000"

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  VoiceCare API Test Suite" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Test 1: Health Check
Write-Host "[1/6] Health Check..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "$BASE_URL/health"
    Write-Host "  SUCCESS - Status: $($health.status)" -ForegroundColor Green
} catch {
    Write-Host "  FAILED" -ForegroundColor Red
}

# Test 2: Register & Login
Write-Host "`n[2/6] Authentication..." -ForegroundColor Yellow
$loginBody = @{
    email = "testdoctor@test.com"
    password = "TestPassword123!"
} | ConvertTo-Json

try {
    $loginResponse = Invoke-RestMethod -Uri "$BASE_URL/api/v1/auth/login" -Method Post -Body $loginBody -ContentType "application/json"
    $token = $loginResponse.access_token
    Write-Host "  SUCCESS - Token received" -ForegroundColor Green
} catch {
    Write-Host "  FAILED - $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Test 3: Get Current User
Write-Host "`n[3/6] Get Current User..." -ForegroundColor Yellow
try {
    $me = Invoke-RestMethod -Uri "$BASE_URL/api/v1/auth/me" `
        -Method Get `
        -Headers @{Authorization = "Bearer $token"}
    Write-Host "  SUCCESS - User: $($me.email), Role: $($me.role)" -ForegroundColor Green
} catch {
    Write-Host "  FAILED - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 4: List Users (should work now)
Write-Host "`n[4/6] List Users..." -ForegroundColor Yellow
try {
    $users = Invoke-RestMethod -Uri "$BASE_URL/api/v1/users" `
        -Method Get `
        -Headers @{Authorization = "Bearer $token"}
    Write-Host "  SUCCESS - Found $($users.Count) users" -ForegroundColor Green
} catch {
    Write-Host "  INFO - $($_.ErrorDetails.Message)" -ForegroundColor Yellow
}

# Test 5: Create Prescription
Write-Host "`n[5/6] Create Prescription..." -ForegroundColor Yellow
$prescriptionBody = @{
    elder_id = "4e59b764-6253-44ac-8bdd-b3920250bc7f"
    medicine_name = "Aspirin"
    dosage = "100mg"
    instructions = "Take with food"
    start_date = (Get-Date).ToString("yyyy-MM-dd")
    frequency_type = "daily"
    frequency_config = @{
        times_per_day = 2
        times = @("08:00", "20:00")
    }
} | ConvertTo-Json -Depth 3

try {
    $prescription = Invoke-RestMethod -Uri "$BASE_URL/api/v1/prescriptions" `
        -Method Post `
        -Body $prescriptionBody `
        -ContentType "application/json" `
        -Headers @{Authorization = "Bearer $token"}
    Write-Host "  SUCCESS - Prescription ID: $($prescription.id)" -ForegroundColor Green
} catch {
    Write-Host "  INFO - $($_.ErrorDetails.Message)" -ForegroundColor Yellow
}

# Test 6: List Alarms  
Write-Host "`n[6/6] List Alarms..." -ForegroundColor Yellow
try {
    $alarms = Invoke-RestMethod -Uri "$BASE_URL/api/v1/alarms" `
        -Method Get `
        -Headers @{Authorization = "Bearer $token"}
    Write-Host "  SUCCESS - Found $($alarms.Count) alarms" -ForegroundColor Green
} catch {
    Write-Host "  INFO - $($_.ErrorDetails.Message)" -ForegroundColor Yellow
}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  Test Complete!" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan
