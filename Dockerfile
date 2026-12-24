FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr tesseract-ocr-fra tesseract-ocr-ara && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 10 --timeout 180 \
    --index-url https://download.pytorch.org/whl/cpu torch
RUN pip install --no-cache-dir --retries 10 --timeout 180 \
    --index-url https://pypi.org/simple -r requirements.txt
COPY . .
EXPOSE 8000 8501
CMD ["uvicorn", "ragconf.api:app", "--host", "0.0.0.0", "--port", "8000"]
