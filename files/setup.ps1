# Pneumonia Detection API - Windows Setup Script
# Run this script: .\setup.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Pneumonia Detection API - Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8 or higher." -ForegroundColor Red
    Write-Host "  Download from: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# Create virtual environment
Write-Host ""
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
} else {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

# Activate virtual environment
Write-Host ""
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host ""
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet

# Install requirements
Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow
Write-Host "This may take a few minutes..." -ForegroundColor Gray
pip install -r requirements.txt --quiet
Write-Host "✓ Dependencies installed" -ForegroundColor Green

# Create necessary directories
Write-Host ""
Write-Host "Creating directories..." -ForegroundColor Yellow
if (-not (Test-Path "models")) { New-Item -ItemType Directory -Path "models" | Out-Null }
if (-not (Test-Path "uploads")) { New-Item -ItemType Directory -Path "uploads" | Out-Null }
if (-not (Test-Path "logs")) { New-Item -ItemType Directory -Path "logs" | Out-Null }
Write-Host "✓ Directories created" -ForegroundColor Green

# Create .env file if it doesn't exist
Write-Host ""
Write-Host "Setting up configuration..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    @"
# Pneumonia Detection API - Environment Configuration

# Flask Configuration
FLASK_APP=app.py
FLASK_ENV=development

# Model Configuration
MODEL_PATH=models/best_pneumonia_model.keras
IMG_HEIGHT=150
IMG_WIDTH=150
CONFIDENCE_THRESHOLD=0.5

# Server Configuration
HOST=0.0.0.0
PORT=5000

# File Upload Configuration
MAX_CONTENT_LENGTH=16777216
UPLOAD_FOLDER=uploads

# Security
SECRET_KEY=change-this-in-production-use-random-string

# Logging
LOG_LEVEL=INFO

# CORS Configuration
CORS_ORIGINS=*
"@ | Out-File -FilePath ".env" -Encoding UTF8
    Write-Host "✓ Configuration file created (.env)" -ForegroundColor Green
} else {
    Write-Host "✓ Configuration file already exists" -ForegroundColor Green
}

# Check for model file
Write-Host ""
Write-Host "Checking for model file..." -ForegroundColor Yellow
if (Test-Path "models/best_pneumonia_model.keras") {
    Write-Host "✓ Model file found" -ForegroundColor Green
} else {
    Write-Host "⚠ Model file not found!" -ForegroundColor Yellow
    Write-Host "  Please copy your model file to: models/best_pneumonia_model.keras" -ForegroundColor Yellow
    Write-Host "  Example:" -ForegroundColor Gray
    Write-Host "    Copy-Item 'C:\path\to\your\best_pneumonia_model.keras' -Destination 'models\'" -ForegroundColor Gray
}

# Summary
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Make sure your model is in: models/best_pneumonia_model.keras" -ForegroundColor White
Write-Host "2. Start the server: python app.py" -ForegroundColor White
Write-Host "3. Test the API: python test_api.py" -ForegroundColor White
Write-Host "4. Open browser: http://localhost:5000" -ForegroundColor White
Write-Host ""
Write-Host "Project structure:" -ForegroundColor Yellow
Get-ChildItem -Directory | Select-Object Name | Format-Table -HideTableHeaders
Write-Host ""
