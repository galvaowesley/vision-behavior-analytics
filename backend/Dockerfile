# Backend image. Build context is the repository root:
#   docker build -f backend/Dockerfile -t vba-backend .
FROM python:3.12-slim

# MediaPipe runtime libraries.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libegl1 libgles2 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/pyproject.toml backend/README.md ./
COPY backend/app ./app
COPY backend/scripts ./scripts

RUN pip install --no-cache-dir -e . \
    && python scripts/download_models.py

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
