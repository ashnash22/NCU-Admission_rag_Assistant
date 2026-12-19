"""
main.py — CLI Launcher for NCU Admission Intelligence API Service.

Usage:
    python src/api/main.py [--host 127.0.0.1] [--port 8000]
"""

import sys
import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.api.app import app


def main():
    parser = argparse.ArgumentParser(description="NCU Admission Intelligence Assistant API Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    args = parser.parse_args()

    print("=" * 65)
    print(" NCU ADMISSION INTELLIGENCE ASSISTANT — API SERVICE")
    print("=" * 65)
    print(f" Serving on: http://{args.host}:{args.port}")
    print(f" Health Check: http://{args.host}:{args.port}/health")
    print(f" Web Interface: http://{args.host}:{args.port}/")
    print(" Press Ctrl+C to terminate.")
    print("=" * 65)

    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
