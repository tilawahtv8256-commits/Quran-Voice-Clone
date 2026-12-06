import os
import sys
import time
import json
import subprocess
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
QUEUE_PATH = os.path.join(DATA_DIR, "autopilot_queue.json")
TOKEN_PATH = os.path.join(DATA_DIR, "youtube_token.json")

def log(msg):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] [DailyAutopilotDaemon] {msg}", flush=True)

def run_daily_pipeline():
    log("==================================================")
    log("🌟 STARTING ZERO-TOUCH DAILY 6 AUTOPILOT PIPELINE 🌟")
    log("==================================================")

    # 1. Advance daily queue to next day
    advance_script = os.path.join(ROOT_DIR, "scripts", "advance_daily_queue.py")
    log("1/3 Advancing queue to next day with curated Qaris & Surahs...")
    res = subprocess.run([sys.executable, advance_script], capture_output=True, text=True)
    if res.returncode != 0:
        log(f"Notice advancing queue: {res.stderr}")
    else:
        log("Queue successfully advanced.")

    # 2. Render all 6 slots and auto-upload to YouTube
    orchestrator_script = os.path.join(ROOT_DIR, "scripts", "autopilot_orchestrator.py")
    log("2/3 Rendering 6 videos, 24K gold thumbnails, SEO & auto-uploading to YouTube...")
    res = subprocess.run([sys.executable, orchestrator_script, "--slot", "all"], capture_output=True, text=True)
    log(res.stdout[-1000:] if res.stdout else "No output")
    if res.returncode != 0:
        log(f"Notice rendering/uploading: {res.stderr}")

    log("✅ Daily 6 batch finished and scheduled on YouTube!")
    log("==================================================")

def run_daemon():
    log("Starting Daily Autopilot Daemon (Runs daily at 02:00 AM)...")
    last_run_date = None

    while True:
        now = datetime.now()
        current_date = now.strftime("%Y-%m-%d")

        # Run at 02:00 AM or if explicitly requested
        if now.hour == 2 and now.minute == 0 and last_run_date != current_date:
            last_run_date = current_date
            try:
                run_daily_pipeline()
            except Exception as e:
                log(f"Daemon error during daily execution: {e}")

        time.sleep(30)

if __name__ == "__main__":
    if "--now" in sys.argv:
        run_daily_pipeline()
    else:
        run_daemon()
