FROM python:3.12-slim

# Install Tesseract OCR + English language data
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng \
        libgl1 \
        libglib2.0-0 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY config.py preprocessor.py parser.py pipeline.py server.py ./

EXPOSE 8008

# Run the API server (using sh -c to parse the OCR_WORKERS env variable)
ENV OCR_WORKERS=1
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port 8008 --workers ${OCR_WORKERS}"]
