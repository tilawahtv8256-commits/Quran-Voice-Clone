import sys, os, json
sys.path.append("scripts")
from youtube_uploader import get_authenticated_service

youtube, err = get_authenticated_service()
if not youtube:
    print("Auth error:", err)
    sys.exit(1)

with open("data/autopilot_queue.json", "r", encoding="utf-8") as f:
    q = json.load(f)

for s in q.get("slots", []):
    vid = (s.get("youtubeUpload") or {}).get("videoId")
    if vid:
        try:
            resp = youtube.videos().list(part="status,contentDetails,snippet", id=vid).execute()
            items = resp.get("items", [])
            if items:
                v = items[0]
                status = v["status"]
                content = v["contentDetails"]
                print(f"Slot {s['slotIndex']} [{s['surahEnglish']}] ({vid}):")
                print(f"  Title: {v['snippet']['title'][:55]}...")
                print(f"  Privacy: {status.get('privacyStatus')} | UploadStatus: {status.get('uploadStatus')}")
                print(f"  LicensedContent: {content.get('licensedContent')}")
                if status.get("rejectionReason"):
                    print(f"  REJECTION REASON: {status.get('rejectionReason')}")
            else:
                print(f"Slot {s['slotIndex']} ({vid}): NOT FOUND on YouTube (Deleted)")
        except Exception as e:
            print(f"Slot {s['slotIndex']} error:", e)
    else:
        print(f"Slot {s['slotIndex']}: No video uploaded yet")
