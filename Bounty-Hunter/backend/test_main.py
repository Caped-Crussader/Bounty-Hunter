# test_main.py
from fastapi.testclient import TestClient
from main import app # Import the 'app' from your main.py

client = TestClient(app)

def test_read_root():
    """Test the root endpoint to ensure the API is running."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "Exoplanet Prediction API is running."}

def test_predict_endpoint_success():
    """Test the /predict endpoint with valid data."""
    # The number of features should match what your model expects.
    # This is just an example with 10 features.
    payload = {"features": [0.1] * 10} 

    response = client.post("/predict", json=payload)
    json_response = response.json()

    assert response.status_code == 200
    assert "prediction" in json_response
    assert "confidence_score" in json_response
    assert json_response["prediction"] in ["CANDIDATE", "FALSE POSITIVE"]

def test_predict_endpoint_invalid_input():
    """Test the /predict endpoint with an empty feature list."""
    payload = {"features": []}

    response = client.post("/predict", json=payload)
    assert response.status_code == 400 # Bad Request
    assert response.json() == {"detail": "Features list cannot be empty."}

def test_health_endpoint():
    """Test the /health endpoint returns OK and a db status key."""
    response = client.get('/health')
    assert response.status_code == 200
    data = response.json()
    assert data.get('status') == 'ok'
    assert 'db' in data