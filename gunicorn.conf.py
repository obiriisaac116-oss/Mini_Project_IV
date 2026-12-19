"""Gunicorn configuration for AutoCare Workshop production deployment.

Works on Render, Fly.io, and any platform that injects PORT.
"""

import multiprocessing
import os

# Render injects PORT; default to 10000 which is Render's standard port.
port = os.environ.get("PORT", "10000")
bind = f"0.0.0.0:{port}"

# 2 workers per CPU is the standard starting point.
# Keep at 2 for Render's free tier (512 MB RAM).
workers = 2
worker_class = "sync"

# Restart workers periodically to guard against memory leaks.
max_requests = 1000
max_requests_jitter = 100

# Send all logs to stdout/stderr so the platform captures them.
accesslog = "-"
errorlog = "-"
loglevel = "info"

# 60 s to handle PDF/Excel generation and seed_all on first deploy.
timeout = 60

# Render's free tier is single-CPU, so preload saves memory.
preload_app = True
