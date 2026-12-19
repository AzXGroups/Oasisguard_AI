# OasisGuard AI v0.8.1 — Single-Container Linux Cloud Deployment
# Default mode (OASISGUARD_UI_MODE=pwa): FastAPI serves the responsive bilingual PWA and API on $PORT (8000).
# Legacy mode (OASISGUARD_UI_MODE=streamlit, build with --build-arg INCLUDE_STREAMLIT=true): FastAPI binds privately to 127.0.0.1:8000; Streamlit serves $PORT.
FROM python:3.12-slim

ARG INCLUDE_STREAMLIT=false

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    OASISGUARD_UI_MODE=pwa \
    OASISGUARD_PUBLIC_DEMO_MODE=true \
    OASISGUARD_DATABASE_PATH=/tmp/oasisguard_demo.db

WORKDIR /app

# Install lean FastAPI PWA runtime dependencies by default (or full Streamlit stack when INCLUDE_STREAMLIT=true)
COPY requirements.txt requirements-pwa.txt ./
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --upgrade pip \
    && if [ "$INCLUDE_STREAMLIT" = "true" ]; then pip install -r requirements.txt; else pip install -r requirements-pwa.txt; fi

# Copy application source and verified historical/cached datasets (secrets excluded via .dockerignore)
COPY app.py ./
COPY .streamlit ./.streamlit
COPY config ./config
COPY data/cache ./data/cache
COPY data/historical ./data/historical
COPY src ./src
COPY backend/app ./backend/app
COPY scripts/start_cloud.sh ./scripts/start_cloud.sh

# Normalize LF line endings and set permissions for non-root user
RUN sed -i 's/\r$//' /app/scripts/start_cloud.sh \
    && chmod +x /app/scripts/start_cloud.sh \
    && useradd --create-home --shell /bin/bash oasisguard \
    && chown -R oasisguard:oasisguard /app

USER oasisguard

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
  CMD python -c "import os, requests; s=requests.Session(); s.trust_env=False; p=os.getenv('PORT','8000'); mode=os.getenv('OASISGUARD_UI_MODE','pwa').lower(); r1=s.get(f'http://127.0.0.1:{p}/api/v1/health' if mode=='pwa' else 'http://127.0.0.1:8000/api/v1/health', timeout=3); ok=(r1.status_code==200); ok=ok and (s.get(f'http://127.0.0.1:{p}/_stcore/health', timeout=3).status_code==200 if mode=='streamlit' else s.get(f'http://127.0.0.1:{p}/', timeout=3).status_code==200); exit(0 if ok else 1)"

CMD ["/app/scripts/start_cloud.sh"]
