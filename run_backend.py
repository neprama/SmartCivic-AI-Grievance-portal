"""
FastAPI Server Launcher for SmartCivic AI.
Usage:
    python run_backend.py
"""

import sys
import os

# Ensure safe UTF-8 output on Windows terminal
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("[*] Starting SmartCivic AI FastAPI Backend on http://127.0.0.1:8000")
    print("[*] Swagger API Docs: http://127.0.0.1:8000/docs")
    print("=" * 60)
    uvicorn.run("smartcivic.api.main:app", host="127.0.0.1", port=8000, reload=True)
