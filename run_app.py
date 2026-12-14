"""
Unified Launcher for SmartCivic AI (FastAPI Backend + React Frontend).
Starts both servers concurrently and opens the dashboard in your default browser.

Usage:
    python run_app.py
"""

import sys
import subprocess
import os
import time
import webbrowser
import signal

# Ensure safe UTF-8 output on Windows terminal
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")


def main():
    print("=" * 70)
    print("[*] SMARTCIVIC AI: EXPLAINABLE DECISION SUPPORT SYSTEM")
    print("=" * 70)
    print("Starting FastAPI Backend (:8000) and React.js Frontend (:5173)...")
    print("-" * 70)

    # 1. Start FastAPI Backend
    backend_cmd = [sys.executable, "run_backend.py"]
    backend_proc = subprocess.Popen(
        backend_cmd,
        cwd=ROOT_DIR,
        shell=False
    )
    print("[+] FastAPI Backend started on http://127.0.0.1:8000 (API Docs: /docs)")

    # 2. Wait for backend to spin up
    time.sleep(2)

    # 3. Start React Frontend (Vite)
    npm_bin = "npm.cmd" if sys.platform == "win32" else "npm"
    frontend_cmd = [npm_bin, "run", "dev"]
    frontend_proc = subprocess.Popen(
        frontend_cmd,
        cwd=FRONTEND_DIR,
        shell=True
    )
    print("[+] React Frontend started on http://localhost:5173")
    print("-" * 70)
    print("[*] Opening http://localhost:5173 in your browser...")
    print("Press Ctrl+C to terminate both servers.")
    print("=" * 70)

    time.sleep(2)
    try:
        webbrowser.open("http://localhost:5173")
    except Exception:
        pass

    try:
        while True:
            time.sleep(1)
            if backend_proc.poll() is not None:
                print("Backend process exited.")
                break
            if frontend_proc.poll() is not None:
                print("Frontend process exited.")
                break
    except KeyboardInterrupt:
        print("\nStopping SmartCivic AI services...")
    finally:
        try:
            backend_proc.terminate()
        except Exception:
            pass
        try:
            frontend_proc.terminate()
        except Exception:
            pass
        print("Done. Goodbye!")


if __name__ == "__main__":
    main()
