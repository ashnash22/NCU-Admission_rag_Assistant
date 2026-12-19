# Multi-stage production container for NCU Admission Intelligence Assistant
FROM python:3.12-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final production stage
FROM python:3.12-slim

WORKDIR /app

# Create non-privileged user for security
RUN groupadd -r ncurag && useradd -r -g ncurag -d /app -s /sbin/nologin ncurag

# Copy installed Python packages from builder
COPY --from=builder /root/.local /home/ncurag/.local
ENV PATH=/home/ncurag/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Copy application codebase and data assets
COPY . /app

# Ensure proper permissions
RUN chown -R ncurag:ncurag /app

USER ncurag

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://127.0.0.1:8000/health || exit 1

CMD ["python", "src/api/wsgi.py"]

