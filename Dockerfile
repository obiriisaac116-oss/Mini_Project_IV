# AutoCare Workshop — production Dockerfile for Fly.io
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies required by psycopg and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    libffi-dev \
    libjpeg-dev \
    zlib1g-dev \
 && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the full project
COPY . .

# Collect static files at build time so WhiteNoise can serve them
ENV DJANGO_SETTINGS_MODULE=workshop.settings.prod
RUN python manage.py collectstatic --noinput || true

# Expose the port Fly.io routes traffic to
EXPOSE 8000

# Start Gunicorn; Fly.io injects PORT automatically
CMD gunicorn workshop.wsgi:application --config gunicorn.conf.py
