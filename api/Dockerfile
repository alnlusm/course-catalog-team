FROM python:3.13-slim AS build
RUN python -m venv /venv
COPY requirements.txt /tmp/requirements.txt
RUN /venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

FROM python:3.13-slim
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data/videos \
    && chown app:app /data/videos
WORKDIR /app
COPY --from=build /venv /venv
COPY --chown=app:app . .
ENV PATH="/venv/bin:$PATH" PYTHONUNBUFFERED=1 VIDEO_DIR=/data/videos
USER app
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=20 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["sh", "-c", "alembic upgrade head && python seed.py && exec uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
