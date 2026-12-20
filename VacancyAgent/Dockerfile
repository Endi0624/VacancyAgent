FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV HOST=0.0.0.0 PYTHONUNBUFFERED=1
RUN useradd -m appuser && mkdir -p /app/results && chown -R appuser:appuser /app
USER appuser
CMD ["python", "server.py"]
