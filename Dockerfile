FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 cookingpup \
    && useradd --uid 10001 --gid 10001 --no-create-home cookingpup \
    && mkdir -p /app /data && chown 10001:10001 /data
WORKDIR /app
COPY --chown=10001:10001 app/*.py VERSION ./
COPY --chown=10001:10001 app/recipes/ ./recipes/
COPY --chown=10001:10001 app/web/ ./web/
COPY --chown=10001:10001 tests/ ./tests/
COPY --chown=10001:10001 photos/ ./photos/
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 KITCHEN_BIND=0.0.0.0 KITCHEN_DB=/data/kitchen.sqlite3 KITCHEN_PHOTOS_DIR=/app/photos
USER 10001:10001
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8765/health',timeout=3).close()"
CMD ["python", "bot.py"]
