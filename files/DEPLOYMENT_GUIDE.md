# Pneumonia Detection API - Complete Deployment Guide

## 📋 Table of Contents
1. [Quick Start](#quick-start)
2. [Local Development](#local-development)
3. [Testing the API](#testing-the-api)
4. [Docker Deployment](#docker-deployment)
5. [Cloud Deployment](#cloud-deployment)
6. [API Documentation](#api-documentation)
7. [Production Considerations](#production-considerations)
8. [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Your trained model file (`best_pneumonia_model.keras`)
- pip (Python package manager)

### 1. Setup Project Structure
```bash
pneumonia-api/
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── Dockerfile                      # Docker configuration
├── docker-compose.yml              # Docker Compose configuration
├── test_api.py                     # API testing script
├── models/                         # Model directory
│   └── best_pneumonia_model.keras # Your trained model
├── uploads/                        # Temporary upload directory
└── logs/                          # Application logs
```

### 2. Install Dependencies
```bash
# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your settings
# Make sure MODEL_PATH points to your model file
```

### 4. Add Your Model
```bash
# Create models directory
mkdir models

# Copy your trained model
cp /path/to/best_pneumonia_model.keras models/
```

### 5. Run the Server
```bash
python app.py
```

The API will be available at `http://localhost:5000`

---

## 💻 Local Development

### Running in Development Mode

```bash
# With Flask development server
python app.py
```

The server will run with auto-reload enabled and debug mode on.

### Project Configuration

Edit `app.py` Config class:
```python
class Config:
    MODEL_PATH = 'models/best_pneumonia_model.keras'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    IMG_HEIGHT = 150
    IMG_WIDTH = 150
    CONFIDENCE_THRESHOLD = 0.5
```

### Environment Variables

Create `.env` file:
```env
FLASK_ENV=development
MODEL_PATH=models/best_pneumonia_model.keras
PORT=5000
HOST=0.0.0.0
```

---

## 🧪 Testing the API

### 1. Using the Test Script

```bash
# Basic tests (no prediction)
python test_api.py

# Full tests with image
python test_api.py path/to/test_xray.jpg
```

### 2. Using cURL

**Health Check:**
```bash
curl http://localhost:5000/health
```

**Get API Info:**
```bash
curl http://localhost:5000/
```

**Make Prediction:**
```bash
curl -X POST -F "image=@xray.jpg" http://localhost:5000/predict
```

### 3. Using Python Requests

```python
import requests

# Upload file
with open('xray.jpg', 'rb') as f:
    files = {'image': f}
    response = requests.post('http://localhost:5000/predict', files=files)
    print(response.json())
```

### 4. Using Postman

1. Open Postman
2. Create new POST request to `http://localhost:5000/predict`
3. Go to Body → form-data
4. Add key: `image`, type: File
5. Choose your X-ray image
6. Send request

---

## 🐳 Docker Deployment

### Build and Run with Docker

#### Option 1: Using Docker directly

```bash
# Build image
docker build -t pneumonia-api .

# Run container
docker run -d \
  -p 5000:5000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/uploads:/app/uploads \
  --name pneumonia-api \
  pneumonia-api
```

#### Option 2: Using Docker Compose (Recommended)

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Restart services
docker-compose restart
```

### Docker Commands Reference

```bash
# Build image
docker-compose build

# Start in foreground (see logs)
docker-compose up

# Start in background
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop containers
docker-compose down

# Restart
docker-compose restart

# Check status
docker-compose ps

# Execute command in container
docker-compose exec api python test_api.py
```

---

## ☁️ Cloud Deployment

### 1. AWS Elastic Beanstalk

```bash
# Install EB CLI
pip install awsebcli

# Initialize EB
eb init -p python-3.10 pneumonia-api

# Create environment
eb create pneumonia-prod

# Deploy
eb deploy

# Open in browser
eb open
```

**Configuration:** Create `.ebextensions/python.config`:
```yaml
option_settings:
  aws:elasticbeanstalk:container:python:
    WSGIPath: app:app
  aws:elasticbeanstalk:application:environment:
    FLASK_ENV: production
```

### 2. Heroku

```bash
# Install Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Create app
heroku create pneumonia-detection-api

# Add buildpack
heroku buildpacks:set heroku/python

# Deploy
git push heroku main

# Open app
heroku open
```

**Procfile:**
```
web: gunicorn app:app --log-file=-
```

### 3. Google Cloud Run

```bash
# Install gcloud CLI
# https://cloud.google.com/sdk/docs/install

# Authenticate
gcloud auth login

# Set project
gcloud config set project YOUR_PROJECT_ID

# Deploy
gcloud run deploy pneumonia-api \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### 4. Azure App Service

```bash
# Install Azure CLI
# https://docs.microsoft.com/en-us/cli/azure/install-azure-cli

# Login
az login

# Create resource group
az group create --name pneumonia-rg --location eastus

# Create app service plan
az appservice plan create \
  --name pneumonia-plan \
  --resource-group pneumonia-rg \
  --sku B1 \
  --is-linux

# Create web app
az webapp create \
  --resource-group pneumonia-rg \
  --plan pneumonia-plan \
  --name pneumonia-detection \
  --runtime "PYTHON:3.10"

# Deploy
az webapp up \
  --name pneumonia-detection \
  --resource-group pneumonia-rg
```

### 5. Digital Ocean App Platform

1. Push code to GitHub
2. Go to Digital Ocean App Platform
3. Create New App
4. Select GitHub repository
5. Configure:
   - Build Command: `pip install -r requirements.txt`
   - Run Command: `gunicorn --bind 0.0.0.0:8080 app:app`
6. Add environment variables
7. Deploy

---

## 📚 API Documentation

### Base URL
```
http://localhost:5000
```

### Endpoints

#### 1. Home - API Information
```http
GET /
```

**Response:**
```json
{
  "message": "Pneumonia Detection API",
  "version": "1.0.0",
  "status": "running",
  "model_loaded": true,
  "endpoints": {
    "/": "API information",
    "/health": "Health check",
    "/predict": "Make prediction",
    "/predict/base64": "Make prediction from base64",
    "/model/info": "Model information"
  }
}
```

#### 2. Health Check
```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "timestamp": "2024-02-15T10:30:00"
}
```

#### 3. Model Information
```http
GET /model/info
```

**Response:**
```json
{
  "model_loaded": true,
  "model_path": "models/best_pneumonia_model.keras",
  "input_shape": [null, 150, 150, 3],
  "output_shape": [null, 1],
  "expected_image_size": [150, 150],
  "classes": ["NORMAL", "PNEUMONIA"],
  "confidence_threshold": 0.5
}
```

#### 4. Predict (File Upload)
```http
POST /predict
Content-Type: multipart/form-data
```

**Request:**
```
Form Data:
  image: (binary file)
```

**Response (Success):**
```json
{
  "class": "PNEUMONIA",
  "confidence": 0.87,
  "raw_prediction": 0.87,
  "is_pneumonia": true,
  "filename": "xray_001.jpg",
  "timestamp": "2024-02-15T10:30:00"
}
```

**Response (Error):**
```json
{
  "error": "Invalid file type",
  "message": "Allowed types: png, jpg, jpeg"
}
```

#### 5. Predict (Base64)
```http
POST /predict/base64
Content-Type: application/json
```

**Request:**
```json
{
  "image": "base64_encoded_string_here..."
}
```

**Response:**
```json
{
  "class": "NORMAL",
  "confidence": 0.92,
  "raw_prediction": 0.08,
  "is_pneumonia": false,
  "timestamp": "2024-02-15T10:30:00"
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad Request (invalid input) |
| 413 | Payload Too Large (file > 16MB) |
| 500 | Internal Server Error |
| 503 | Service Unavailable (model not loaded) |

### Error Response Format
```json
{
  "error": "Error type",
  "message": "Detailed error message"
}
```

---

## 🔒 Production Considerations

### 1. Security

**Add API Key Authentication:**
```python
from functools import wraps
from flask import request

def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if api_key != 'your-secure-api-key':
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/predict', methods=['POST'])
@require_api_key
def predict():
    # ... prediction code
```

**Add Rate Limiting:**
```bash
pip install flask-limiter
```

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per hour"]
)

@app.route('/predict', methods=['POST'])
@limiter.limit("10 per minute")
def predict():
    # ... prediction code
```

### 2. Performance Optimization

**Use Gunicorn (Production Server):**
```bash
gunicorn --bind 0.0.0.0:5000 --workers 4 --timeout 120 app:app
```

**Number of Workers:**
```
workers = (2 × number_of_cpu_cores) + 1
```

**Enable Caching:**
```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@app.route('/model/info')
@cache.cached(timeout=300)
def model_info():
    # ... cached for 5 minutes
```

### 3. Monitoring

**Add Logging:**
```python
import logging
from logging.handlers import RotatingFileHandler

# Configure logging
handler = RotatingFileHandler('logs/api.log', maxBytes=10000000, backupCount=3)
handler.setLevel(logging.INFO)
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
handler.setFormatter(formatter)
app.logger.addHandler(handler)
```

**Add Metrics:**
```python
from prometheus_flask_exporter import PrometheusMetrics

metrics = PrometheusMetrics(app)
# Access metrics at /metrics
```

### 4. Database Integration

For storing prediction history:

```python
from flask_sqlalchemy import SQLAlchemy

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///predictions.db'
db = SQLAlchemy(app)

class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255))
    prediction = db.Column(db.String(50))
    confidence = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
```

### 5. HTTPS Configuration

**Using Nginx:**
```nginx
server {
    listen 443 ssl;
    server_name api.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 🔧 Troubleshooting

### Common Issues

#### Issue 1: Model Not Loading
```
Error: Model not loaded
```

**Solutions:**
1. Check model file exists:
   ```bash
   ls -la models/best_pneumonia_model.keras
   ```

2. Check MODEL_PATH in config:
   ```python
   MODEL_PATH = 'models/best_pneumonia_model.keras'
   ```

3. Check file permissions:
   ```bash
   chmod 644 models/best_pneumonia_model.keras
   ```

#### Issue 2: Out of Memory
```
ResourceExhaustedError: OOM when allocating tensor
```

**Solutions:**
1. Reduce number of workers:
   ```bash
   gunicorn --workers 2 app:app
   ```

2. Use CPU-only TensorFlow:
   ```bash
   pip uninstall tensorflow
   pip install tensorflow-cpu
   ```

3. Add memory limit in Docker:
   ```bash
   docker run -m 2g pneumonia-api
   ```

#### Issue 3: Slow Predictions
```
Predictions taking too long
```

**Solutions:**
1. Use TensorFlow Lite:
   ```python
   # Convert model to TFLite
   converter = tf.lite.TFLiteConverter.from_keras_model(model)
   tflite_model = converter.convert()
   ```

2. Enable GPU (if available):
   ```python
   gpus = tf.config.list_physical_devices('GPU')
   if gpus:
       tf.config.experimental.set_memory_growth(gpus[0], True)
   ```

3. Batch predictions:
   ```python
   # Process multiple images at once
   predictions = model.predict(batch_of_images)
   ```

#### Issue 4: CORS Errors
```
Access-Control-Allow-Origin error
```

**Solution:**
Already handled with flask-cors, but configure specific origins:
```python
from flask_cors import CORS

CORS(app, resources={
    r"/*": {
        "origins": ["http://localhost:3000", "https://yourdomain.com"]
    }
})
```

#### Issue 5: File Upload Errors
```
413 Request Entity Too Large
```

**Solution:**
Increase max file size:
```python
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32MB
```

---

## 📊 Performance Benchmarks

Typical performance on different hardware:

| Hardware | Prediction Time | Throughput |
|----------|----------------|------------|
| CPU (4 cores) | ~200ms | 5 req/s |
| CPU (8 cores) | ~100ms | 10 req/s |
| GPU (T4) | ~50ms | 20 req/s |
| GPU (V100) | ~20ms | 50 req/s |

---

## 🎯 Next Steps

1. **Add Frontend:**
   - Create React/Vue/Angular frontend
   - Use Streamlit for quick UI

2. **Improve Model:**
   - Add Grad-CAM visualization
   - Implement ensemble models
   - Add uncertainty estimation

3. **Add Features:**
   - Batch prediction endpoint
   - Prediction history
   - User authentication
   - Email notifications

4. **Scale:**
   - Deploy on Kubernetes
   - Add load balancer
   - Implement auto-scaling

---

## 📞 Support

For issues or questions:
- Check logs: `tail -f logs/api.log`
- Run tests: `python test_api.py`
- Check health: `curl http://localhost:5000/health`

---

## 📄 License

MIT License - Feel free to use for your projects!
