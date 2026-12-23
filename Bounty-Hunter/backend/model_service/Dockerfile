FROM python:3.7-slim

WORKDIR /app

# System deps for building wheels and runtime
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    python3-dev \
    libffi-dev \
    libssl-dev \
    wget \
    gfortran \
    libopenblas-dev \
    liblapack-dev \
    zlib1g-dev \
    libjpeg-dev \
    && rm -rf /var/lib/apt/lists/*

# Ensure a numpy compatible with TF 1.13.1
RUN pip install --no-cache-dir pip==23.0.1
RUN pip install --no-cache-dir numpy==1.16.4

# Install tensorflow 1.13.1 and a small web server
COPY model_service/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the model code (astronet) so it can import as a package
COPY exoplanet-ml/ /app/exoplanet-ml/

ENV PYTHONPATH="/app/exoplanet-ml:${PYTHONPATH:-}"
# Show startup messages in the logs right away.
ENV PYTHONUNBUFFERED=1

COPY model_service/app.py model_service/fits_preprocessing.py ./

EXPOSE 8500

CMD ["gunicorn", "-b", "0.0.0.0:8500", "app:app", "--workers", "1", "--timeout", "120"]
