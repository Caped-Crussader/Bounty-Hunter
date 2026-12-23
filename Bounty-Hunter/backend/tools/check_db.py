"""Print the ten most recent saved predictions, to check the database connection."""
import os

import psycopg2
from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()
    url = os.getenv("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set.")
    conn = psycopg2.connect(url)
    try:
        # Never print the URL itself: it contains the password.
        info = conn.info
        print(f"Connected to {info.dbname} on {info.host}:{info.port}")
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, created_at, prediction, confidence_score "
                "FROM public.predictions ORDER BY created_at DESC LIMIT 10"
            )
            for row in cur.fetchall():
                print(row)
    finally:
        conn.close()
