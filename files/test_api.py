"""
Test client for Pneumonia Detection API
Usage: python test_api.py
"""

import requests
import base64
import json
from pathlib import Path

# API Configuration
API_URL = "http://localhost:5000"

def test_health_check():
    """Test the health check endpoint"""
    print("\n" + "="*60)
    print("Testing Health Check Endpoint")
    print("="*60)
    
    response = requests.get(f"{API_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def test_home():
    """Test the home endpoint"""
    print("\n" + "="*60)
    print("Testing Home Endpoint")
    print("="*60)
    
    response = requests.get(f"{API_URL}/")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def test_model_info():
    """Test the model info endpoint"""
    print("\n" + "="*60)
    print("Testing Model Info Endpoint")
    print("="*60)
    
    response = requests.get(f"{API_URL}/model/info")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 200

def test_predict_with_file(image_path):
    """Test prediction with file upload"""
    print("\n" + "="*60)
    print(f"Testing Prediction with File: {image_path}")
    print("="*60)
    
    if not Path(image_path).exists():
        print(f"❌ Error: Image file not found: {image_path}")
        return False
    
    # Open image file
    with open(image_path, 'rb') as f:
        files = {'image': f}
        response = requests.post(f"{API_URL}/predict", files=files)
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Prediction Results:")
        print(f"   Class: {result['class']}")
        print(f"   Confidence: {result['confidence']:.2%}")
        print(f"   Is Pneumonia: {result['is_pneumonia']}")
        print(f"   Raw Prediction: {result['raw_prediction']:.4f}")
        print(f"   Timestamp: {result['timestamp']}")
        
        # Color-coded output
        if result['class'] == 'PNEUMONIA':
            print(f"\n   🔴 PNEUMONIA DETECTED (Confidence: {result['confidence']:.1%})")
        else:
            print(f"\n   🟢 NORMAL X-RAY (Confidence: {result['confidence']:.1%})")
        
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False

def test_predict_with_base64(image_path):
    """Test prediction with base64 encoded image"""
    print("\n" + "="*60)
    print(f"Testing Prediction with Base64: {image_path}")
    print("="*60)
    
    if not Path(image_path).exists():
        print(f"❌ Error: Image file not found: {image_path}")
        return False
    
    # Read and encode image
    with open(image_path, 'rb') as f:
        image_data = base64.b64encode(f.read()).decode('utf-8')
    
    # Send request
    payload = {'image': image_data}
    headers = {'Content-Type': 'application/json'}
    response = requests.post(
        f"{API_URL}/predict/base64",
        json=payload,
        headers=headers
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n✅ Prediction Results:")
        print(f"   Class: {result['class']}")
        print(f"   Confidence: {result['confidence']:.2%}")
        print(f"   Is Pneumonia: {result['is_pneumonia']}")
        
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False

def test_invalid_file():
    """Test with invalid file type"""
    print("\n" + "="*60)
    print("Testing Invalid File Type")
    print("="*60)
    
    # Create a fake text file
    files = {'image': ('test.txt', b'This is not an image', 'text/plain')}
    response = requests.post(f"{API_URL}/predict", files=files)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 400

def test_no_file():
    """Test with no file provided"""
    print("\n" + "="*60)
    print("Testing No File Provided")
    print("="*60)
    
    response = requests.post(f"{API_URL}/predict")
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    return response.status_code == 400

def run_all_tests(test_image_path=None):
    """Run all API tests"""
    print("\n" + "="*60)
    print("PNEUMONIA DETECTION API - TEST SUITE")
    print("="*60)
    
    results = {}
    
    # Basic endpoint tests
    results['Health Check'] = test_health_check()
    results['Home'] = test_home()
    results['Model Info'] = test_model_info()
    
    # Error handling tests
    results['Invalid File Type'] = test_invalid_file()
    results['No File Provided'] = test_no_file()
    
    # Prediction tests (if image path provided)
    if test_image_path:
        results['File Upload Prediction'] = test_predict_with_file(test_image_path)
        results['Base64 Prediction'] = test_predict_with_base64(test_image_path)
    else:
        print("\n⚠️  No test image provided. Skipping prediction tests.")
        print("   Usage: python test_api.py <path_to_test_image>")
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name:<30} {status}")
    
    total = len(results)
    passed = sum(results.values())
    print(f"\nTotal: {passed}/{total} tests passed")
    
    return passed == total

if __name__ == "__main__":
    import sys
    
    # Get test image path from command line argument
    test_image = sys.argv[1] if len(sys.argv) > 1 else None
    
    # Check if API is running
    try:
        requests.get(f"{API_URL}/health", timeout=2)
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to API")
        print(f"   Make sure the server is running at {API_URL}")
        print("   Start it with: python app.py")
        sys.exit(1)
    
    # Run tests
    success = run_all_tests(test_image)
    
    sys.exit(0 if success else 1)
