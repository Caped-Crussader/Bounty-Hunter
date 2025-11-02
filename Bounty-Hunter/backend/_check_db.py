from dotenv import load_dotenv
import os
import psycopg2

load_dotenv()
url = os.getenv('DATABASE_URL')
print('Using DATABASE_URL:', (url[:80] + '...') if url else 'None')
conn = psycopg2.connect(url)
cur = conn.cursor()
cur.execute('SELECT id, created_at, prediction, confidence_score, input_features FROM public.predictions ORDER BY created_at DESC LIMIT 10')
rows = cur.fetchall()
print('Rows returned:', len(rows))
for r in rows:
    print(r)
cur.close()
conn.close()
