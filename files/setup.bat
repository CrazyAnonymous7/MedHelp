@echo off
echo ========================================
echo Pneumonia Detection API - Setup
echo ========================================
echo.

:: Check Python
echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found!
    echo Please install Python 3.8 or higher from https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Python found
echo.

:: Create virtual environment
echo Creating virtual environment...
if exist venv (
    echo [OK] Virtual environment already exists
) else (
    python -m venv venv
    echo [OK] Virtual environment created
)
echo.

:: Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo.

:: Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip --quiet
echo.

:: Install requirements
echo Installing dependencies (this may take a few minutes)...
pip install -r requirements.txt
echo [OK] Dependencies installed
echo.

:: Create directories
echo Creating directories...
if not exist models mkdir models
if not exist uploads mkdir uploads
if not exist logs mkdir logs
echo [OK] Directories created
echo.

:: Create .env file
echo Setting up configuration...
if not exist .env (
    (
        echo # Pneumonia Detection API - Environment Configuration
        echo.
        echo # Flask Configuration
        echo FLASK_APP=app.py
        echo FLASK_ENV=development
        echo.
        echo # Model Configuration
        echo MODEL_PATH=models/best_pneumonia_model.keras
        echo IMG_HEIGHT=150
        echo IMG_WIDTH=150
        echo CONFIDENCE_THRESHOLD=0.5
        echo.
        echo # Server Configuration
        echo HOST=0.0.0.0
        echo PORT=5000
        echo.
        echo # File Upload Configuration
        echo MAX_CONTENT_LENGTH=16777216
        echo UPLOAD_FOLDER=uploads
        echo.
        echo # Security
        echo SECRET_KEY=change-this-in-production-use-random-string
        echo.
        echo # Logging
        echo LOG_LEVEL=INFO
        echo.
        echo # CORS Configuration
        echo CORS_ORIGINS=*
    ) > .env
    echo [OK] Configuration file created (.env^)
) else (
    echo [OK] Configuration file already exists
)
echo.

:: Check for model
echo Checking for model file...
if exist models\best_pneumonia_model.keras (
    echo [OK] Model file found
) else (
    echo [WARNING] Model file not found!
    echo Please copy your model file to: models\best_pneumonia_model.keras
    echo.
    echo Example:
    echo   copy "C:\path\to\your\best_pneumonia_model.keras" models\
)
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Make sure your model is in: models\best_pneumonia_model.keras
echo 2. Start the server: python app.py
echo 3. Test the API: python test_api.py
echo 4. Open browser: http://localhost:5000
echo.
pause
