# Pneumonia Detection API - Backend Deployment

A production-ready Flask REST API for detecting pneumonia from chest X-ray images using a trained CNN model.

## 🎯 Quick Start (5 Minutes)

### 1. Clone/Setup Project
```bash
# Create project directory
mkdir pneumonia-api
cd pneumonia-api

# Copy all files here
```

### 2. Install Dependencies
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install packages
pip install -r requirements.txt
```

### 3. Add Your Model
```bash
# Create models directory
mkdir models

# Copy your trained model
cp /path/to/best_pneumonia_model.keras models/
```

### 4. Run Server
```bash
python app.py
```

Server running at `http://localhost:5000` 🚀

### 5. Test API
```bash
# In a new terminal
python test_api.py path/to/xray_image.jpg
```

## 📁 Project Structure
```
pneumonia-api/
├── app.py                    # Main Flask application
├── requirements.txt          # Dependencies
├── test_api.py              # API testing script
├── test_interface.html      # Web UI for testing
├── Dockerfile               # Docker configuration
├── docker-compose.yml       # Docker Compose config
├── .env.example            # Environment variables
├── DEPLOYMENT_GUIDE.md     # Complete deployment guide
├── models/                 # Model directory
│   └── best_pneumonia_model.keras
├── uploads/                # Temporary uploads
└── logs/                   # Application logs
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API information |
| GET | `/health` | Health check |
| GET | `/model/info` | Model details |
| POST | `/predict` | Predict from file upload |
| POST | `/predict/base64` | Predict from base64 image |

## 💻 Usage Examples

### Python
```python
import requests

# Upload file
with open('xray.jpg', 'rb') as f:
    files = {'image': f}
    response = requests.post('http://localhost:5000/predict', files=files)
    result = response.json()
    
print(f"Prediction: {result['class']}")
print(f"Confidence: {result['confidence']:.2%}")
```

### cURL
```bash
curl -X POST -F "image=@xray.jpg" http://localhost:5000/predict
```

### JavaScript (Fetch)
```javascript
const formData = new FormData();
formData.append('image', fileInput.files[0]);

const response = await fetch('http://localhost:5000/predict', {
    method: 'POST',
    body: formData
});

const result = await response.json();
console.log(result);
```

## 🐳 Docker Deployment

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

## 🌐 Test Web Interface

Open `test_interface.html` in your browser while the server is running.

Features:
- Drag & drop image upload
- Real-time API status
- Visual prediction results
- Mobile responsive

## 📊 API Response Format

### Success Response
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

### Error Response
```json
{
  "error": "Invalid file type",
  "message": "Allowed types: png, jpg, jpeg"
}
```

## ⚙️ Configuration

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

## 🚀 Production Deployment

### Option 1: Heroku
```bash
heroku create pneumonia-api
git push heroku main
```

### Option 2: AWS
```bash
eb init -p python-3.10 pneumonia-api
eb create production
eb deploy
```

### Option 3: Docker
```bash
docker build -t pneumonia-api .
docker run -p 5000:5000 pneumonia-api
```

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for detailed instructions.

## 🔒 Security Considerations

### For Production:
1. **Add authentication** (API keys, JWT)
2. **Enable HTTPS** (SSL/TLS certificates)
3. **Add rate limiting** (prevent abuse)
4. **Input validation** (sanitize uploads)
5. **Error handling** (don't expose internals)
6. **Logging** (track usage and errors)

Example with API key:
```python
@app.before_request
def check_api_key():
    if request.endpoint != 'health':
        api_key = request.headers.get('X-API-Key')
        if api_key != os.getenv('API_KEY'):
            return jsonify({'error': 'Invalid API key'}), 401
```

## 📈 Performance

Typical response times:
- CPU (4 cores): ~200ms per prediction
- GPU (T4): ~50ms per prediction

Throughput:
- CPU: ~5 requests/second
- GPU: ~20 requests/second

## 🐛 Troubleshooting

### Server won't start
```bash
# Check if port 5000 is in use
lsof -i :5000

# Kill process using port
kill -9 <PID>
```

### Model not loading
```bash
# Verify model file exists
ls -la models/best_pneumonia_model.keras

# Check file permissions
chmod 644 models/best_pneumonia_model.keras

# Test model loading
python -c "from tensorflow import keras; keras.models.load_model('models/best_pneumonia_model.keras')"
```

### Out of memory
```bash
# Use CPU-only TensorFlow (smaller)
pip uninstall tensorflow
pip install tensorflow-cpu
```

### CORS errors
Already handled with flask-cors. To configure specific origins:
```python
CORS(app, resources={r"/*": {"origins": ["http://localhost:3000"]}})
```

## 📚 Documentation

- [Complete Deployment Guide](DEPLOYMENT_GUIDE.md) - Step-by-step deployment
- [API Documentation](#-api-endpoints) - All endpoints and examples
- Test your API: `python test_api.py`

## 🛠️ Development

### Running in Development Mode
```bash
# Enable debug mode
export FLASK_ENV=development
python app.py
```

### Adding New Endpoints
```python
@app.route('/new-endpoint', methods=['POST'])
def new_endpoint():
    # Your code here
    return jsonify({'result': 'success'})
```

### Running Tests
```bash
# Basic tests
python test_api.py

# With test image
python test_api.py path/to/test_image.jpg

# Using pytest (if installed)
pytest tests/
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/NewFeature`)
3. Commit changes (`git commit -m 'Add NewFeature'`)
4. Push to branch (`git push origin feature/NewFeature`)
5. Open Pull Request

## 📝 Notes

- This API is for educational/demo purposes
- Not intended for actual medical diagnosis
- Always consult healthcare professionals for medical decisions
- Model accuracy depends on training data quality

## 📄 License

MIT License - Free to use for any purpose

## 🆘 Support

- Check logs: `tail -f logs/api.log`
- Test endpoints: `python test_api.py`
- Check health: `curl http://localhost:5000/health`
- Open an issue on GitHub

## 🎓 Next Steps

1. **Improve Model**: Train with more data, try transfer learning
2. **Add Features**: Batch prediction, history tracking, user accounts
3. **Scale**: Deploy on cloud, add load balancing, use Kubernetes
4. **Monitor**: Add logging, metrics, alerting
5. **Secure**: Add authentication, HTTPS, rate limiting

---

Built with ❤️ using Flask, TensorFlow, and Python
