import json

with open("data/autopilot_queue.json", "r", encoding="utf-8") as f:
    q = json.load(f)

for s in q.get("slots", []):
    s["qari"] = "qari_asad_attari"
    s["qariName"] = "Qari Asad Raza Attari (Dawat-e-Islami)"
    if s["slotIndex"] == 5:
        s["status"] = "pending"
        s["progress"] = 0
        s["stage"] = "Queued for VoiceStudio Rendering"
        s["youtubeUpload"] = None

with open("data/autopilot_queue.json", "w", encoding="utf-8") as f:
    json.dump(q, f, indent=2, ensure_ascii=False)

print("Updated autopilot_queue.json to universal qari_asad_attari safe voice profile!")
