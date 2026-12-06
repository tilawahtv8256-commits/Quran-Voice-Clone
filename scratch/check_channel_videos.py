import sys, os, json
sys.path.append("scripts")
from youtube_uploader import get_authenticated_service

youtube, err = get_authenticated_service()
if not youtube:
    print("Auth error:", err)
    sys.exit(1)

# Get channel's uploads playlist ID
ch_res = youtube.channels().list(part="contentDetails", mine=True).execute()
uploads_playlist_id = ch_res["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
print("Uploads playlist ID:", uploads_playlist_id)

# Fetch last 15 items in playlist
pl_items = youtube.playlistItems().list(part="snippet,contentDetails", playlistId=uploads_playlist_id, maxResults=15).execute()

for it in pl_items.get("items", []):
    vid = it["contentDetails"]["videoId"]
    title = it["snippet"]["title"]
    published = it["snippet"]["publishedAt"]
    v_res = youtube.videos().list(part="status,contentDetails", id=vid).execute()
    v_items = v_res.get("items", [])
    if v_items:
        v = v_items[0]
        status = v.get("status", {})
        content = v.get("contentDetails", {})
        print(f"Video ID: {vid}")
        print(f"  Title: {title}")
        print(f"  Published: {published}")
        print(f"  Privacy: {status.get('privacyStatus')} | Upload: {status.get('uploadStatus')}")
        print(f"  LicensedContent: {content.get('licensedContent')}")
        if status.get("rejectionReason"):
            print(f"  Rejection: {status.get('rejectionReason')}")
        print("-" * 50)
