import json
import os
import time

QUEUE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "autopilot_queue.json")

def render_once():
    os.system("cls" if os.name == "nt" else "clear")
    if not os.path.exists(QUEUE_PATH):
        print("Queue file not found:", QUEUE_PATH)
        return
    with open(QUEUE_PATH, "r", encoding="utf-8") as f:
        q = json.load(f)
    print(f"=== TILAWAT AUTOPILOT LIVE PROGRESS | Date: {q.get('activeDate')} | Updated: {q.get('updatedAt', '-')} ===")
    for s in q.get("slots", []):
        yt = s.get("youtubeUpload") or {}
        vid = yt.get("videoId", "-")
        stage = (s.get("stage") or "")[:38]
        print(f"Slot {s['slotIndex']:02d} [{s['time']}] | {s['status']:13s} | {s['progress']:3d}% | {s.get('tier','-'):11s} | {s['surahEnglish']:13s} | {stage:38s} | YT:{vid}")

if __name__ == "__main__":
    try:
        while True:
            render_once()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\nStopped progress watcher.")
