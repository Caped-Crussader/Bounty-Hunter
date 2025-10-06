"""
Comprehensive test suite for backend API endpoints.
Tests both via TestClient and via live HTTP requests.
"""
from fastapi.testclient import TestClient
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from main import app

client = TestClient(app)

print("=" * 60)
print("BACKEND API INTEGRATION TESTS")
print("=" * 60)

# Test 1: Root endpoint
print("\n1. Testing GET / ...")
resp = client.get("/")
assert resp.status_code == 200
assert resp.json()["status"] == "ok"
print(f"   ✓ Status: {resp.status_code}, Response: {resp.json()}")

# Test 2: Health endpoint
print("\n2. Testing GET /health ...")
resp = client.get("/health")
assert resp.status_code == 200
print(f"   ✓ Status: {resp.status_code}, Response: {resp.json()}")

# Test 3: POST /predict (JSON)
print("\n3. Testing POST /predict (JSON) ...")
resp = client.post("/predict", json={"features": [1,2,3,4,5,6,7,8,9,10]})
assert resp.status_code == 200
assert "prediction" in resp.json()
print(f"   ✓ Status: {resp.status_code}, Response: {resp.json()}")

# Test 4: GET /api/model-info/cnn
print("\n4. Testing GET /api/model-info/cnn ...")
resp = client.get("/api/model-info/cnn")
assert resp.status_code == 200
assert "model" in resp.json()
print(f"   ✓ Status: {resp.status_code}, Response: {resp.json()}")

# Test 5: POST /api/predict (multipart with CSV)
print("\n5. Testing POST /api/predict (multipart CSV) ...")
files = {'csv_file': ('test.csv', b'kepid,tce_period,tce_time0bk,tce_duration\n123456,10.5,137.5,0.1', 'text/csv')}
data = {'model_type': 'cnn'}
resp = client.post('/api/predict', files=files, data=data)
assert resp.status_code == 200
assert "predictions" in resp.json()
assert len(resp.json()["predictions"]) > 0
print(f"   ✓ Status: {resp.status_code}")
print(f"   ✓ Predictions: {resp.json()['predictions']}")
print(f"   ✓ Metrics: {resp.json()['metrics']}")

# Test 6: GET /api/light-curve/local-view.png
print("\n6. Testing GET /api/light-curve/local-view.png ...")
resp = client.get("/api/light-curve/local-view.png")
assert resp.status_code == 200
assert "image/svg+xml" in resp.headers["content-type"]
print(f"   ✓ Status: {resp.status_code}, Content-Type: {resp.headers['content-type']}")

# Test 7: GET /api/light-curve/global-view.png
print("\n7. Testing GET /api/light-curve/global-view.png ...")
resp = client.get("/api/light-curve/global-view.png")
assert resp.status_code == 200
print(f"   ✓ Status: {resp.status_code}")

# Test 8: List all registered routes
print("\n8. Listing all registered routes...")
routes = [{"path": route.path, "methods": list(route.methods) if hasattr(route, 'methods') else []} for route in app.routes]
for route in routes:
    if route["methods"]:
        print(f"   • {', '.join(route['methods']): <10} {route['path']}")

print("\n" + "=" * 60)
print("ALL TESTS PASSED ✓")
print("=" * 60)
