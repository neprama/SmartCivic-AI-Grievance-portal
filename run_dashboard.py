"""
Runner script for SmartCivic AI Dashboard.
Usage:
    python run_dashboard.py
or
    streamlit run smartcivic/dashboard/app.py
"""

import sys
import subprocess
import os

if __name__ == "__main__":
    app_path = os.path.join(os.path.dirname(__file__), "smartcivic", "dashboard", "app.py")
    print("=" * 60)
    print("🚀 Launching SmartCivic AI Municipal Decision Support System...")
    print("=" * 60)
    cmd = [sys.executable, "-m", "streamlit", "run", app_path, "--server.headless", "true"]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\nShutdown SmartCivic AI Dashboard.")
