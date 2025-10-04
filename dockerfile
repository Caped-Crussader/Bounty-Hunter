# Use Ubuntu 18.04 LTS for legacy compatibility
FROM ubuntu:18.04

ENV DEBIAN_FRONTEND=noninteractive

# Install prerequisites
RUN apt-get update && \
    apt-get install -y \
      curl wget unzip \
      openjdk-8-jdk \
      python3.6 python3.6-dev python3-pip python3-venv \
      protobuf-compiler \
      git build-essential \
      zlib1g-dev libjpeg-dev \
      gfortran libopenblas-dev liblapack-dev locales \
    && rm -rf /var/lib/apt/lists/*

# Set python3.6 as default python
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.6 1
RUN update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.6 1

# Add repo to path
ENV PATH="/root/bin:${PATH}"
ENV PYTHONPATH="/workspace/exoplanet-ml:${PYTHONPATH}"

ENV TCE_CSV_FILE="/workspace/astronet/dr24_tce.csv"
ENV KEPLER_DATA_DIR="/workspace/astronet/kepler"
ENV TFRECORD_DIR="/workspace/astronet/tfrecord"
ENV MODEL_DIR="/workspace/astronet/model/"


ENV LC_ALL=C.UTF-8
ENV LANG=C.UTF-8

RUN apt-get update && \
    apt-get install -y gfortran libopenblas-dev liblapack-dev && \
    rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --no-cache-dir numpy==1.16.6
RUN python3 -m pip install --no-cache-dir pydl==0.7.0


# Install Python dependencies (TensorFlow 1.x era)
RUN python3 -m pip install --no-cache-dir \
      pip==20.3.4 setuptools==44.1.1 wheel==0.36.2 ipython seaborn scikit-learn>=1.3.0
RUN python3 -m pip install --no-cache-dir \
      pillow==8.4.0 scipy==1.2.3 matplotlib==3.0.3 pandas==1.1.5 pytest==5.4.3
RUN python3 -m pip install --no-cache-dir \
      tensorflow==1.13.1 protobuf==3.6.1 astropy==3.2.3 lightkurve==1.9.0 


WORKDIR /workspace

# Clone the repository
RUN git clone https://github.com/google-research/exoplanet-ml.git .

# Compile protobuf manually (light_curve.proto)
RUN protoc --python_out=exoplanet-ml/light_curve \
           exoplanet-ml/light_curve/light_curve.proto

# Ensure modules are importable
RUN touch exoplanet-ml/astronet/__init__.py && \
    touch exoplanet-ml/light_curve/__init__.py && \
    touch exoplanet-ml/tf_util/__init__.py

# Run tests
CMD ["pytest", "exoplanet-ml/astronet", "exoplanet-ml/light_curve", "-v"]
