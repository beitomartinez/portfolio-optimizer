FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

COPY requirements.lock ./requirements.lock
RUN python -m pip install --no-cache-dir --disable-pip-version-check \
    -r requirements.lock

RUN addgroup --system app && adduser --system --ingroup app app
COPY --chown=app:app src/ ./src/

ENV PYTHONPATH=/app/src
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c 'import os, urllib.request; urllib.request.urlopen("http://127.0.0.1:" + os.getenv("PORT", "8000") + "/health", timeout=3)'

CMD ["sh", "-c", "exec python -m uvicorn portfolio_optimizer.main:app --host 0.0.0.0 --port \"$PORT\""]
