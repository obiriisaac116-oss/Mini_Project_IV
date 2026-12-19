"""Gunicorn configuration for AutoCare Workshop production deployment."""

import multiprocessing

# Bind to the port Fly.io injects via the PORT environment variable.
import os
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# 2 workers per CPU core is the standard starting point.
workers = multiprocessing.cpu_count() * 2 + 1

# Keep workers alive between requests (reduces process-spawn overhead).
worker_class = "sync"
worker_connections = 1000

# Restart workers after this many requests to guard against memory leaks.
max_requests = 1000
max_requests_jitter = 100

# Logging: send to stdout/stderr so Fly.io log aggregation captures everything.
accesslog = "-"
errorlog = "-"
loglevel = "info"

# Timeout: 30 s is enough for all report/PDF generation in this project.
timeout = 30
