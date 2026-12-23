FROM python:3.11-slim

WORKDIR /app

# Install system dependencies needed to build certain wheels (psycopg2 etc.)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    python3-dev \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

## Install numpy compatible with current requirements
RUN pip install --no-cache-dir numpy==2.3.3

RUN python3 -m pip install --upgrade pip
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY exoplanet-ml/ ./exoplanet-ml/
COPY create_placeholder.py .
# Generate a placeholder model at build time so the image starts even if
# a real model.pkl isn't provided in the build context. This will create
# `model.pkl` if one does not already exist.
RUN python create_placeholder.py || true

# ENV PYTHONPATH="/app:${PYTHONPATH:-}"

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]