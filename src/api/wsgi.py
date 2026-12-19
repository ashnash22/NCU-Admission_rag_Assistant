"""
wsgi.py — Production WSGI Entry Point for NCU Admission Intelligence Assistant.

Compatible with Gunicorn, Waitress, uWSGI, and containerized runtimes.
Example commands:
  Waitress (Windows/Linux): waitress-serve --host=127.0.0.1 --port=8000 src.api.wsgi:application
  Gunicorn (Linux): gunicorn -w 4 -b 0.0.0.0:8000 src.api.wsgi:application
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.api.app import app as application

if __name__ == "__main__":
    # If invoked directly, fallback to app.run
    application.run(host="127.0.0.1", port=8000)

