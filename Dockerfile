# OasisGuard AI v0.7.1 — Single-Container Linux Cloud Deployment
# FastAPI binds privately to 127.0.0.1:8000 (not exposed publicly); Streamlit serves $PORT (8501).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8501 \
    OASISGUARD_PUBLIC_DEMO_MODE=true \
    OASISGUARD_DATABASE_PATH=/tmp/oasisguard_demo.db

WORKDIR /app

# Install Python dependencies
COPY requirements.txt ./
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy application source (secrets and local DBs excluded via .dockerignore)
COPY app.py ./
COPY .streamlit ./.streamlit
COPY config ./config
COPY data/cache ./data/cache
COPY src ./src
COPY backend/app ./backend/app
COPY scripts/start_cloud.sh ./scripts/start_cloud.sh

# Normalize LF line endings and set permissions for non-root user
RUN sed -i 's/\r$//' /app/scripts/start_cloud.sh \
    && chmod +x /app/scripts/start_cloud.sh \
    && useradd --create-home --shell /bin/bash oasisguard \
    && chown -R oasisguard:oasisguard /app

USER oasisguard

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
  CMD python -c "import os, requests; s=requests.Session(); s.trust_env=False; p=os.getenv('PORT','8501'); r1=s.get('http://127.0.0.1:8000/api/v1/health', timeout=3); r2=s.get(f'http://127.0.0.1:{p}/_stcore/health', timeout=3); exit(0 if r1.status_code==200 and r2.status_code==200 else 1)"

CMD ["/app/scripts/start_cloud.sh"]
