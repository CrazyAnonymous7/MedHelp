"""
Pneumonia Detection API - Flask Backend
A production-ready REST API for pneumonia detection from chest X-ray images
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import tensorflow as tf
from tensorflow import keras
import numpy as np
from PIL import Image
import io
import base64
import os
import json
import tempfile
import zipfile
from datetime import datetime
import logging
from werkzeug.utils import secure_filename

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
class Config:
    MODEL_PATH = 'models/pneumonia_detection_model.keras'  # Update with your model path
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
    IMG_HEIGHT = 150
    IMG_WIDTH = 150
    UPLOAD_FOLDER = 'uploads'
    CONFIDENCE_THRESHOLD = 0.5

app.config.from_object(Config)

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global variable to hold the model
model = None

def _normalize_inputlayer_config(node):
    """
    Keras 3 .keras archives may store InputLayer with `batch_shape`, while
    older tf.keras expects `batch_input_shape`.
    """
    if isinstance(node, dict):
        if node.get('class_name') == 'InputLayer' and isinstance(node.get('config'), dict):
            cfg = node['config']
            if 'batch_shape' in cfg and 'batch_input_shape' not in cfg:
                cfg['batch_input_shape'] = cfg.pop('batch_shape')

        for value in node.values():
            _normalize_inputlayer_config(value)

    elif isinstance(node, list):
        for item in node:
            _normalize_inputlayer_config(item)

def _normalize_dtype_policy(node):
    """Convert Keras 3 DTypePolicy dicts to plain dtype strings for tf.keras 2.x."""
    if isinstance(node, dict):
        for key, value in list(node.items()):
            if (
                key == 'dtype'
                and isinstance(value, dict)
                and value.get('class_name') == 'DTypePolicy'
            ):
                node[key] = value.get('config', {}).get('name', 'float32')
            else:
                _normalize_dtype_policy(value)
    elif isinstance(node, list):
        for item in node:
            _normalize_dtype_policy(item)

def _load_keras3_archive_with_tfkeras(model_path):
    """
    Compatibility loader for Keras 3 .keras files on tf.keras 2.15 runtime.
    """
    with zipfile.ZipFile(model_path, 'r') as archive:
        members = set(archive.namelist())
        if 'config.json' not in members or 'model.weights.h5' not in members:
            raise ValueError("Unsupported .keras archive structure")

        config = json.loads(archive.read('config.json'))
        _normalize_inputlayer_config(config)
        _normalize_dtype_policy(config)
        model_obj = keras.models.model_from_json(json.dumps(config))

        with tempfile.NamedTemporaryFile(suffix='.weights.h5', delete=False) as temp_weights:
            temp_weights.write(archive.read('model.weights.h5'))
            temp_weights_path = temp_weights.name

    try:
        model_obj.load_weights(temp_weights_path)
    finally:
        if os.path.exists(temp_weights_path):
            os.remove(temp_weights_path)

    return model_obj

def load_model():
    """Load the trained model"""
    global model
    try:
        logger.info(f"Loading model from {app.config['MODEL_PATH']}")
        model = keras.models.load_model(app.config['MODEL_PATH'])
        logger.info("Model loaded successfully")
        return True
    except Exception as e:
        logger.warning(f"Standard model load failed: {str(e)}")

        # Compatibility path for Keras 3 model archives.
        try:
            model = _load_keras3_archive_with_tfkeras(app.config['MODEL_PATH'])
            logger.info("Model loaded successfully using Keras compatibility loader")
            return True
        except Exception as compat_error:
            logger.error(f"Error loading model: {str(compat_error)}")
            return False

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def preprocess_image(image):
    """
    Preprocess image for model prediction
    
    Args:
        image: PIL Image object
    
    Returns:
        numpy array ready for prediction
    """
    # Resize image
    image = image.resize((app.config['IMG_HEIGHT'], app.config['IMG_WIDTH']))
    
    # Convert to RGB if necessary
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Convert to array and normalize
    img_array = np.array(image)
    img_array = img_array / 255.0
    
    # Add batch dimension
    img_array = np.expand_dims(img_array, axis=0)
    
    return img_array

def make_prediction(img_array):
    """
    Make prediction using the loaded model
    
    Args:
        img_array: preprocessed image array
    
    Returns:
        dict with prediction results
    """
    # Get prediction
    prediction = model.predict(img_array, verbose=0)[0][0]
    
    # Determine class and confidence
    if prediction > app.config['CONFIDENCE_THRESHOLD']:
        predicted_class = 'PNEUMONIA'
        confidence = float(prediction)
    else:
        predicted_class = 'NORMAL'
        confidence = float(1 - prediction)
    
    return {
        'class': predicted_class,
        'confidence': confidence,
        'raw_prediction': float(prediction),
        'is_pneumonia': bool(prediction > app.config['CONFIDENCE_THRESHOLD'])  # Convert to Python bool
    }

# ==================== API ROUTES ====================

@app.route('/')
def home():
    """Home route - API information"""
    return jsonify({
        'message': 'Pneumonia Detection API',
        'version': '1.0.0',
        'status': 'running',
        'model_loaded': model is not None,
        'endpoints': {
            '/': 'API information',
            '/health': 'Health check',
            '/predict': 'Make prediction (POST with image)',
            '/predict/base64': 'Make prediction from base64 image (POST)',
            '/model/info': 'Model information'
        }
    })

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': model is not None,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/predict', methods=['POST'])
def predict():
    """
    Predict pneumonia from uploaded image file
    
    Expected: multipart/form-data with 'image' field
    Returns: JSON with prediction results
    """
    try:
        # Check if model is loaded
        if model is None:
            return jsonify({
                'error': 'Model not loaded',
                'message': 'Server is starting up, please try again'
            }), 503
        
        # Check if image is in request
        if 'image' not in request.files:
            return jsonify({
                'error': 'No image provided',
                'message': 'Please upload an image file'
            }), 400
        
        file = request.files['image']
        
        # Check if file is selected
        if file.filename == '':
            return jsonify({
                'error': 'No file selected',
                'message': 'Please select an image file'
            }), 400
        
        # Check if file type is allowed
        if not allowed_file(file.filename):
            return jsonify({
                'error': 'Invalid file type',
                'message': f'Allowed types: {", ".join(app.config["ALLOWED_EXTENSIONS"])}'
            }), 400
        
        # Read and preprocess image
        image_bytes = file.read()
        image = Image.open(io.BytesIO(image_bytes))
        
        logger.info(f"Processing image: {file.filename}")
        
        # Preprocess
        img_array = preprocess_image(image)
        
        # Make prediction
        result = make_prediction(img_array)
        
        # Add metadata
        result['filename'] = secure_filename(file.filename)
        result['timestamp'] = datetime.now().isoformat()
        
        logger.info(f"Prediction: {result['class']} (confidence: {result['confidence']:.2%})")
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error in prediction: {str(e)}")
        return jsonify({
            'error': 'Prediction failed',
            'message': str(e)
        }), 500

@app.route('/predict/base64', methods=['POST'])
def predict_base64():
    """
    Predict pneumonia from base64 encoded image
    
    Expected JSON: {"image": "base64_encoded_string"}
    Returns: JSON with prediction results
    """
    try:
        # Check if model is loaded
        if model is None:
            return jsonify({
                'error': 'Model not loaded',
                'message': 'Server is starting up, please try again'
            }), 503
        
        # Get JSON data
        data = request.get_json()
        
        if not data or 'image' not in data:
            return jsonify({
                'error': 'No image data',
                'message': 'Please provide base64 encoded image in "image" field'
            }), 400
        
        # Decode base64 image
        image_data = data['image']
        
        # Remove data URL prefix if present
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        # Decode and open image
        image_bytes = base64.b64decode(image_data)
        image = Image.open(io.BytesIO(image_bytes))
        
        logger.info("Processing base64 image")
        
        # Preprocess
        img_array = preprocess_image(image)
        
        # Make prediction
        result = make_prediction(img_array)
        
        # Add metadata
        result['timestamp'] = datetime.now().isoformat()
        
        logger.info(f"Prediction: {result['class']} (confidence: {result['confidence']:.2%})")
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error in base64 prediction: {str(e)}")
        return jsonify({
            'error': 'Prediction failed',
            'message': str(e)
        }), 500

@app.route('/model/info')
def model_info():
    """Get information about the loaded model"""
    if model is None:
        return jsonify({
            'error': 'Model not loaded'
        }), 503
    
    try:
        # Get model information
        input_shape = model.input_shape
        output_shape = model.output_shape
        
        return jsonify({
            'model_loaded': True,
            'model_path': app.config['MODEL_PATH'],
            'input_shape': list(input_shape),
            'output_shape': list(output_shape),
            'expected_image_size': [app.config['IMG_HEIGHT'], app.config['IMG_WIDTH']],
            'classes': ['NORMAL', 'PNEUMONIA'],
            'confidence_threshold': app.config['CONFIDENCE_THRESHOLD']
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting model info: {str(e)}")
        return jsonify({
            'error': 'Failed to get model info',
            'message': str(e)
        }), 500

@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error"""
    return jsonify({
        'error': 'File too large',
        'message': f'Maximum file size is {app.config["MAX_CONTENT_LENGTH"] // (1024*1024)}MB'
    }), 413

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'error': 'Endpoint not found',
        'message': 'The requested endpoint does not exist'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred'
    }), 500

# ==================== STARTUP ====================

if __name__ == '__main__':
    # Load model on startup
    logger.info("Starting Pneumonia Detection API...")
    
    if load_model():
        logger.info("✅ Model loaded successfully")
    else:
        logger.error("❌ Failed to load model - predictions will not work")
    
    # Run the app
    app.run(
        host='0.0.0.0',  # Listen on all interfaces
        port=5000,
        debug=True  # Set to False in production
    )
