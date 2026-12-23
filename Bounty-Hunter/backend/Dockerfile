FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py ./
COPY migrations/ ./migrations/
# Copy model.pkl if it is in the build context. Writing it as "model.pk[l]"
# makes it optional, so the build doesn't fail when the file is missing.
COPY create_placeholder.py model.pk[l] ./
# Only generate a placeholder model if no model.pkl was provided.
RUN if [ -f model.pkl ]; then \
        echo "Using model.pkl from the build context"; \
    else \
        echo "WARNING: no model.pkl found, generating a placeholder model"; \
        python create_placeholder.py; \
    fi

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
