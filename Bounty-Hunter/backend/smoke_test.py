from fastapi.testclient import TestClient
import sys
import json

sys.path.append('.')
from main import app

client = TestClient(app)

def pretty_print(resp):
    try:
        body = resp.json()
    except Exception:
        body = resp.text
    print(f"{resp.request.method} {resp.request.url} -> {resp.status_code}\n{json.dumps(body, indent=2) if isinstance(body, dict) else body}\n")

def main():
    # Root
    r = client.get('/')
    pretty_print(r)

    # Model info
    r = client.get('/api/model-info/cnn')
    pretty_print(r)

    # Predict (multipart/form-data) with a tiny CSV file
    files = {'csv_file': ('test.csv', '1,2,3,4,5,6,7,8,9,10')}
    data = {'model_type': 'cnn'}
    r = client.post('/api/predict', files=files, data=data)
    pretty_print(r)

    # Request placeholder images
    r = client.get('/api/light-curve/local-view.png')
    print(f"GET /api/light-curve/local-view.png -> {r.status_code}, content-type={r.headers.get('content-type')}")
    r = client.get('/api/light-curve/global-view.png')
    print(f"GET /api/light-curve/global-view.png -> {r.status_code}, content-type={r.headers.get('content-type')}")

    # Try FITS preprocessing path: upload a tiny dummy FITS file
    try:
        # Minimal FITS bytes — may not be a fully valid Kepler FITS but tests import handling
        dummy_fits = b'SIMPLE  =                    T / dummy FITS\nEND\n'
        # send files as a list of tuples to represent multiple form fields with same name
        files = [
            ('fits_files', ('dummy.fits', dummy_fits, 'application/fits')),
        ]
        data = {'model_type': 'cnn', 'period': '1.0', 't0': '0.5', 'duration': '0.1'}
        r = client.post('/api/predict', files=files, data=data)
        print(f"POST /api/predict with FITS -> {r.status_code}\n{r.text}\n")
    except Exception as e:
        print('Error during FITS upload test:', e)

if __name__ == '__main__':
    main()
