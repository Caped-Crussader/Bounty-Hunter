"""
Final validation script - tests backend API and prepares for deployment
"""
from fastapi.testclient import TestClient
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from main import app

client = TestClient(app)

print("\n" + "="*70)
print(" FINAL PRE-DEPLOYMENT VALIDATION")
print("="*70)

tests_passed = 0
tests_failed = 0

def test(name, func):
    global tests_passed, tests_failed
    try:
        func()
        print(f"✓ {name}")
        tests_passed += 1
    except AssertionError as e:
        print(f"✗ {name}: {e}")
        tests_failed += 1
    except Exception as e:
        print(f"✗ {name}: {type(e).__name__}: {e}")
        tests_failed += 1

# Test Suite
test("GET / returns 200", lambda: client.get("/").status_code == 200 or (_ for _ in ()).throw(AssertionError("Failed")))
test("GET /health returns 200", lambda: client.get("/health").status_code == 200 or (_ for _ in ()).throw(AssertionError("Failed")))
test("POST /predict accepts JSON", lambda: client.post("/predict", json={"features": list(range(10))}).status_code == 200 or (_ for _ in ()).throw(AssertionError("Failed")))
test("GET /api/model-info/cnn returns model metadata", lambda: "model" in client.get("/api/model-info/cnn").json() or (_ for _ in ()).throw(AssertionError("Failed")))
test("POST /api/predict accepts CSV upload", lambda: client.post("/api/predict", files={'csv_file': ('test.csv', b'1,2,3,4,5,6,7,8,9,10', 'text/csv')}, data={'model_type': 'cnn'}).status_code == 200 or (_ for _ in ()).throw(AssertionError("Failed")))
test("GET /api/light-curve/test.png returns SVG", lambda: "image/svg" in client.get("/api/light-curve/test.png").headers["content-type"] or (_ for _ in ()).throw(AssertionError("Failed")))

print("\n" + "="*70)
print(f" RESULTS: {tests_passed} passed, {tests_failed} failed")
print("="*70)

if tests_failed == 0:
    print("\n✓ ALL TESTS PASSED - Backend is ready for deployment!")
    print("\nNext steps:")
    print("1. Build Docker images:")
    print("   cd backend && docker build -t exoplanet-backend .")
    print("2. Test Docker container:")
    print("   docker run -p 8000:8080 exoplanet-backend")
    print("3. Deploy to Google Cloud Run:")
    print("   gcloud run deploy exoplanet-backend --source .")
else:
    print("\n✗ Some tests failed - fix issues before deployment")
    sys.exit(1)
