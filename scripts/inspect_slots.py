import json

with open("data/autopilot_queue.json", "r", encoding="utf-8") as f:
    q = json.load(f)

for s in q.get("slots", []):
    print(f"Slot {s['slotIndex']}: Surah {s['surahNumber']} ({s['surahEnglish']}) -> Qari: {s.get('qari')} ({s.get('qariName')}) | status: {s.get('status')}")
