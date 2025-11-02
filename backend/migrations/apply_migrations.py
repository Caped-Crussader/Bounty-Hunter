"""Simple migration runner for applying SQL files in the migrations/ directory.

Usage:
  python migrations/apply_migrations.py

It reads DATABASE_URL from the environment (loads .env automatically if present).
"""
import os
import glob
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def apply_migrations(database_url=None):
    database_url = database_url or os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not set in environment or .env")

    sql_files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), "*.sql")))
    if not sql_files:
        print("No migration files found in migrations/")
        return

    conn = psycopg2.connect(database_url)
    try:
        with conn:
            with conn.cursor() as cur:
                for path in sql_files:
                    print(f"Applying {os.path.basename(path)}")
                    with open(path, 'r', encoding='utf-8') as f:
                        sql = f.read()
                    cur.execute(sql)
        print("Migrations applied successfully")
    finally:
        conn.close()

if __name__ == '__main__':
    apply_migrations()
