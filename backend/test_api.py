from fastapi.testclient import TestClient
import io

from main import app

client = TestClient(app)

files = {
    'csv_file': ('test.csv', b'kepid,tce_period,tce_time0bk,tce_duration\n123456,10.5,137.5,0.1', 'text/csv')
}

data = {
    'model_type': 'cnn'
}

resp = client.post('/api/predict', files=files, data=data)
print('status', resp.status_code)
try:
    print(resp.json())
except Exception as e:
    print('Response content:', resp.content)
