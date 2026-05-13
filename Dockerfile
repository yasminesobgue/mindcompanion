FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directory for SQLite + models
RUN mkdir -p /data/models

# Environment defaults (override at runtime)
ENV FLASK_ENV=production
ENV RENDER_DISK_PATH=/data
ENV PORT=5000

# Expose port
EXPOSE 5000

# Start
CMD ["bash", "startup.sh"]
