FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini .
COPY migrations migrations
COPY app app
# Event snapshots live here. A named volume mounted on this path inherits the owner on first use.
RUN mkdir -p /data/snapshots && chown nobody:nogroup /data/snapshots
USER nobody
# Applies migrations on start. Fine for a single instance; move to a separate job when scaling out.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
