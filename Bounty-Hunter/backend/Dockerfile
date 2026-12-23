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
# Copy model.pkl if it is in the build context. Writing it as "model.pk[l]"
# makes it optional, so the build doesn't fail when the file is missing.
COPY create_placeholder.py model.pk[l] ./
# Only generate a placeholder model if no model.pkl was provided.
RUN if [ -f model.pkl ]; then \
        echo "Using model.pkl from the build context"; \
    else \
        echo "WARNING: no model.pkl found, generating a placeholder model"; \
        python create_placeholder.py || true; \
    fi

# ENV PYTHONPATH="/app:${PYTHONPATH:-}"

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]