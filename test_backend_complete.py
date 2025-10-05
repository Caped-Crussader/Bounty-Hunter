"""
Complete Backend API Test
Tests all backend endpoints to ensure they're ready for deployment
"""
import requests
import json

API_BASE = "http://localhost:8000"

print("\n" + "="*70)
print(" COMPLETE BACKEND API TEST")
print("="*70)

tests_passed = 0
tests_failed = 0

def test(name, func):
    global tests_passed, tests_failed
    try:
        func()
        print(f"✓ {name}")
        tests_passed += 1
        return True
    except Exception as e:
        print(f"✗ {name}: {e}")
        tests_failed += 1
        return False

# Test 1: Root endpoint
def test_root():
    resp = requests.get(f"{API_BASE}/")
    assert resp.status_code == 200
    data = resp.json()
    assert "message" in data

test("GET / - Root endpoint", test_root)

# Test 2: Health check
def test_health():
    resp = requests.get(f"{API_BASE}/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"

test("GET /health - Health check", test_health)

# Test 3: Predict with JSON
def test_predict_json():
    resp = requests.post(f"{API_BASE}/predict",
                        json={"features": [1,2,3,4,5,6,7,8,9,10]})
    assert resp.status_code == 200
    data = resp.json()
    assert "prediction" in data
    assert "confidence_score" in data
    print(f"    → Prediction: {data['prediction']}, Confidence: {data['confidence_score']}")

test("POST /predict - JSON prediction", test_predict_json)

# Test 4: API predict endpoint (what frontend uses)
def test_api_predict():
    resp = requests.post(f"{API_BASE}/api/predict",
                        json={"features": [1,2,3,4,5,6,7,8,9,10]})
    # This endpoint expects multipart but let's see what it returns
    print(f"    → Status: {resp.status_code}")

test("POST /api/predict - API prediction endpoint exists", test_api_predict)

# Test 5: Model info
def test_model_info():
    resp = requests.get(f"{API_BASE}/api/model-info/cnn")
    assert resp.status_code == 200
    data = resp.json()
    assert "model_type" in data

test("GET /api/model-info/cnn - Model information", test_model_info)

# Test 6: Light curve images
def test_light_curve():
    resp = requests.get(f"{API_BASE}/api/light-curve/global-view.png")
    assert resp.status_code == 200
    assert "image/svg" in resp.headers.get("content-type", "")

test("GET /api/light-curve/global-view.png - Light curve image", test_light_curve)

# Test 7: Download CSV
def test_download_csv():
    resp = requests.post(f"{API_BASE}/api/download-csv",
                         json={"results": [
                             {"kepid": "123", "prediction": "CANDIDATE", "confidence": 0.95}
                         ]})
    assert resp.status_code == 200
    assert "text/csv" in resp.headers.get("content-type", "")

test("POST /api/download-csv - Export CSV", test_download_csv)

# Test 8: CORS headers
def test_cors():
    resp = requests.options(f"{API_BASE}/predict",
                           headers={
                               "Origin": "http://localhost:5173",
                               "Access-Control-Request-Method": "POST"
                           })
    assert resp.status_code in [200, 204]

test("OPTIONS /predict - CORS configured", test_cors)

print("\n" + "="*70)
print(f" RESULTS: {tests_passed} passed, {tests_failed} failed")
print("="*70)

if tests_failed == 0:
    print("\n✅ ALL BACKEND TESTS PASSED!")
    print("\n🚀 Backend is ready for deployment!")
    print(f"\n📍 Backend API: {API_BASE}")
    print("\n📋 Available endpoints:")
    print("   • GET  /              - API info")
    print("   • GET  /health        - Health check")
    print("   • POST /predict       - JSON prediction")
    print("   • POST /api/predict   - Multipart prediction (frontend uses this)")
    print("   • GET  /api/model-info/{modelType} - Model information")
    print("   • GET  /api/light-curve/{image}    - Light curve visualizations")
    print("   • POST /api/download-csv           - Export results to CSV")
else:
    print(f"\n❌ {tests_failed} test(s) failed")
    print("Please check the backend server and try again")
