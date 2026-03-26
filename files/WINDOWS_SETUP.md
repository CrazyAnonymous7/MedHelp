# Windows Setup Guide - Quick Start

## 🪟 For Windows Users

### Method 1: Automated Setup (Easiest) ✨

**Option A: Using Batch File (Works on all Windows)**
```cmd
# Double-click setup.bat
# OR run in Command Prompt:
setup.bat
```

**Option B: Using PowerShell (Windows 10/11)**
```powershell
# Right-click setup.ps1 → Run with PowerShell
# OR run in PowerShell:
.\setup.ps1
```

### Method 2: Manual Setup (Step by Step)

#### 1. Create Virtual Environment
```cmd
python -m venv venv
```

#### 2. Activate Virtual Environment
```cmd
venv\Scripts\activate
```

You should see `(venv)` in your prompt.

#### 3. Install Dependencies
```cmd
pip install -r requirements.txt
```

#### 4. Create Directories
```cmd
mkdir models
mkdir uploads
mkdir logs
```

#### 5. Create .env File

Create a file named `.env` (without .example) with this content:

```env
FLASK_APP=app.py
FLASK_ENV=development
MODEL_PATH=models/best_pneumonia_model.keras
IMG_HEIGHT=150
IMG_WIDTH=150
CONFIDENCE_THRESHOLD=0.5
HOST=0.0.0.0
PORT=5000
MAX_CONTENT_LENGTH=16777216
UPLOAD_FOLDER=uploads
SECRET_KEY=change-this-in-production
LOG_LEVEL=INFO
CORS_ORIGINS=*
```

**Creating .env in different ways:**

**Using Command Prompt:**
```cmd
copy NUL .env
notepad .env
```
Then paste the content above and save.

**Using PowerShell:**
```powershell
New-Item .env -ItemType File
notepad .env
```
Then paste the content above and save.

**Using File Explorer:**
1. Open Notepad
2. Paste the content above
3. Click File → Save As
4. Set "File name" to `.env`
5. Set "Save as type" to "All Files (*.*)"
6. Click Save

#### 6. Copy Your Model
```cmd
copy "C:\path\to\your\best_pneumonia_model.keras" models\
```

Replace `C:\path\to\your\` with your actual path.

**Example:**
```cmd
copy "C:\Users\user\Downloads\best_pneumonia_model.keras" models\
```

#### 7. Start the Server
```cmd
python app.py
```

Server will start at `http://localhost:5000`

## 🧪 Testing

### Test with Python Script
```cmd
python test_api.py
```

Or with an image:
```cmd
python test_api.py C:\path\to\xray_image.jpg
```

### Test with Web Interface
1. Make sure server is running (`python app.py`)
2. Open `test_interface.html` in your browser
3. Drag and drop an X-ray image

### Test with cURL (if installed)
```cmd
curl -X POST -F "image=@xray.jpg" http://localhost:5000/predict
```

## 📁 Your Project Should Look Like This

```
C:\Users\user\Downloads\files\
├── app.py
├── requirements.txt
├── test_api.py
├── test_interface.html
├── setup.bat
├── setup.ps1
├── .env                    ← You need to create this
├── Dockerfile
├── docker-compose.yml
├── README.md
├── DEPLOYMENT_GUIDE.md
├── models\
│   └── best_pneumonia_model.keras  ← Copy your model here
├── uploads\                ← Auto-created
└── logs\                   ← Auto-created
```

## ⚠️ Common Windows Issues

### Issue 1: "python is not recognized"
**Solution:** Install Python from https://python.org/downloads/
Make sure to check "Add Python to PATH" during installation.

### Issue 2: PowerShell script won't run
```
.\setup.ps1 : File cannot be loaded because running scripts is disabled
```

**Solution:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\setup.ps1
```

Or just use the batch file instead:
```cmd
setup.bat
```

### Issue 3: Virtual environment activation fails
**Solution:** Try this instead:
```cmd
venv\Scripts\activate.bat
```

### Issue 4: Can't create .env file in File Explorer
Windows hides the file because it starts with a dot.

**Solution:** Use Command Prompt or PowerShell:
```cmd
echo. > .env
notepad .env
```

### Issue 5: "No module named 'flask'"
**Solution:** Make sure virtual environment is activated:
```cmd
venv\Scripts\activate
pip install -r requirements.txt
```

### Issue 6: Port 5000 already in use
**Solution:** 
```cmd
# Find what's using port 5000
netstat -ano | findstr :5000

# Kill the process (replace PID with actual number)
taskkill /PID <PID> /F

# Or use a different port
python app.py
# Then edit app.py and change port=5000 to port=8000
```

## 🔄 Deactivating Virtual Environment

When you're done:
```cmd
deactivate
```

## 🚀 Quick Commands Reference

```cmd
# Activate environment
venv\Scripts\activate

# Start server
python app.py

# Run tests
python test_api.py path\to\image.jpg

# Stop server
Press Ctrl+C

# Deactivate environment
deactivate
```

## 📞 Getting Help

If you're still having issues:

1. Check Python version:
   ```cmd
   python --version
   ```
   Should be 3.8 or higher.

2. Check if model exists:
   ```cmd
   dir models\best_pneumonia_model.keras
   ```

3. Check if packages installed:
   ```cmd
   pip list
   ```

4. Check server logs:
   ```cmd
   type logs\api.log
   ```

5. Test health endpoint:
   ```cmd
   curl http://localhost:5000/health
   ```
   Or open in browser: http://localhost:5000/health

## 🎯 Next Steps After Setup

1. **Test the API:**
   - Open http://localhost:5000 in browser
   - You should see API information

2. **Use the Web Interface:**
   - Open `test_interface.html`
   - Upload an X-ray image
   - Get prediction

3. **Make API Calls:**
   - Use Python script
   - Use cURL
   - Use Postman

4. **Deploy to Production:**
   - See DEPLOYMENT_GUIDE.md
   - Deploy to Heroku, AWS, etc.

---

**Quick Start Summary:**
```cmd
# 1. Run setup
setup.bat

# 2. Copy your model
copy "path\to\your\model.keras" models\

# 3. Start server
python app.py

# 4. Test
python test_api.py
```

That's it! 🎉
