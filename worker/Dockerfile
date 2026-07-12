FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY worker/requirements.txt ./worker-requirements.txt
RUN pip install --no-cache-dir -r worker-requirements.txt

# Reuse the exact same SQLAlchemy models / config / scheduler logic as the API
# so worker and backend can never drift out of sync.
COPY backend/app ./app
COPY worker/worker.py ./worker.py

CMD ["python", "worker.py"]
