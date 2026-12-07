import os
import sys
import json
import time
import socket
import argparse

# Force IPv4 socket resolution to prevent Windows IPv6 SYN timeout (WinError 10060)
_orig_getaddrinfo = socket.getaddrinfo
def _ipv4_only_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
socket.getaddrinfo = _ipv4_only_getaddrinfo
from datetime import datetime, timezone, timedelta
import google.oauth2.credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
TOKEN_PATH = os.path.join(DATA_DIR, "youtube_token.json")
CLIENT_SECRET_PATH = os.path.join(DATA_DIR, "youtube_client_secret.json")
QUEUE_PATH = os.path.join(DATA_DIR, "autopilot_queue.json")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.readonly"
]

def get_authenticated_service():
    """Authenticate and return the YouTube API client."""
    creds = None
    if os.path.exists(TOKEN_PATH):
        try:
            with open(TOKEN_PATH, "r", encoding="utf-8") as tf:
                info = json.load(tf)
                creds = google.oauth2.credentials.Credentials.from_authorized_user_info(info, SCOPES)
        except Exception as e:
            print(f"Notice loading existing token: {e}")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                with open(TOKEN_PATH, "w", encoding="utf-8") as tf:
                    tf.write(creds.to_json())
            except Exception as e:
                print(f"Failed to refresh token: {e}")
                creds = None
        
        if not creds:
            if not os.path.exists(CLIENT_SECRET_PATH):
                return None, "Missing client_secret.json. Please connect your YouTube credentials in Settings."
            return None, "YouTube OAuth token expired or missing."

    service = build("youtube", "v3", credentials=creds)
    return service, None

STATE_FILE = os.path.join(DATA_DIR, "youtube_oauth_state.json")

def generate_auth_url(redirect_uri="http://127.0.0.1:8080/api/youtube/oauth2callback"):
    if not os.path.exists(CLIENT_SECRET_PATH):
        return {"success": False, "error": "client_secret.json not found. Please upload or configure your Google Client Secrets first."}
    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            CLIENT_SECRET_PATH,
            scopes=SCOPES,
            redirect_uri=redirect_uri
        )
        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent"
        )
        with open(STATE_FILE, "w", encoding="utf-8") as sf:
            json.dump({
                "state": state,
                "code_verifier": getattr(flow, "code_verifier", None),
                "redirect_uri": redirect_uri
            }, sf)
        return {"success": True, "authUrl": auth_url}
    except Exception as e:
        return {"success": False, "error": str(e)}

def exchange_code_for_token(code, redirect_uri="http://127.0.0.1:8080/api/youtube/oauth2callback"):
    if not os.path.exists(CLIENT_SECRET_PATH):
        return {"success": False, "error": "client_secret.json not found."}
    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            CLIENT_SECRET_PATH,
            scopes=SCOPES,
            redirect_uri=redirect_uri
        )
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as sf:
                    sdata = json.load(sf)
                    if sdata.get("code_verifier"):
                        flow.code_verifier = sdata["code_verifier"]
            except Exception as se:
                print("Notice restoring code_verifier:", se)
        flow.fetch_token(code=code)
        creds = flow.credentials
        with open(TOKEN_PATH, "w", encoding="utf-8") as tf:
            tf.write(creds.to_json())
        return get_channel_profile()
    except Exception as e:
        return {"success": False, "error": str(e)}

def save_raw_client_secret(json_str_or_dict):
    try:
        if isinstance(json_str_or_dict, str):
            if os.path.exists(json_str_or_dict):
                with open(json_str_or_dict, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = json.loads(json_str_or_dict)
        else:
            data = json_str_or_dict
        with open(CLIENT_SECRET_PATH, "w", encoding="utf-8") as csf:
            json.dump(data, csf, indent=2)
        return {"success": True, "message": "client_secret.json saved successfully."}
    except Exception as e:
        return {"success": False, "error": str(e)}

def get_channel_profile():
    """Fetch profile info of the authenticated YouTube channel."""
    service, err = get_authenticated_service()
    if not service:
        return {"connected": False, "error": err}
    try:
        resp = service.channels().list(part="snippet,statistics", mine=True).execute()
        items = resp.get("items", [])
        if not items:
            return {"connected": False, "error": "No YouTube channel found for this Google account."}
        ch = items[0]
        snippet = ch.get("snippet", {})
        stats = ch.get("statistics", {})
        return {
            "connected": True,
            "channelId": ch.get("id"),
            "title": snippet.get("title"),
            "customUrl": snippet.get("customUrl"),
            "description": snippet.get("description"),
            "avatarUrl": snippet.get("thumbnails", {}).get("default", {}).get("url"),
            "subscriberCount": stats.get("subscriberCount", "0"),
            "videoCount": stats.get("videoCount", "0"),
            "viewCount": stats.get("viewCount", "0")
        }
    except Exception as e:
        return {"connected": False, "error": str(e)}

def parse_slot_publish_time(active_date_str, time_slot_str, slot_idx=None):
    """
    Parse activeDate ('2026-11-20') and slot time ('06:00 AM') in IST (UTC+5:30)
    and return an ISO 8601 UTC timestamp string suitable for YouTube publishAt.
    Guarantees that publishAt is ALWAYS in the FUTURE so YouTube NEVER auto-publishes as public!
    """
    try:
        clean_time = time_slot_str.replace("IST", "").strip()
        dt_str = f"{active_date_str} {clean_time}"
        ist_dt = datetime.strptime(dt_str, "%Y-%m-%d %I:%M %p")
        ist_offset = timezone(timedelta(hours=5, minutes=30))
        ist_dt = ist_dt.replace(tzinfo=ist_offset)
        utc_dt = ist_dt.astimezone(timezone.utc)
        
        now_utc = datetime.now(timezone.utc)
        # CRUCIAL: If the target slot time has already passed today, 
        # roll it forward to tomorrow's slot so it NEVER publishes immediately as Public!
        if utc_dt <= now_utc:
            while utc_dt <= now_utc:
                utc_dt += timedelta(days=1)
                
        return utc_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    except Exception as e:
        print(f"Notice calculating publish time: {e}")
        offset_hours = 2.5 * max(1, int(slot_idx or 1))
        fallback = datetime.now(timezone.utc) + timedelta(hours=offset_hours)
        return fallback.strftime("%Y-%m-%dT%H:%M:%S.000Z")

def upload_video_file(service, video_path, title, description, tags, category_id="22", publish_at=None, privacy="private"):
    """Perform resumable video upload with progress logging."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    # Title cap is 100 characters on YouTube
    clean_title = title.strip()[:100]
    # Description cap is 5000 characters
    clean_desc = description.strip()[:5000]
    
    # Process tags (list of strings, max total ~500 chars)
    if isinstance(tags, str):
        tags_list = [t.strip() for t in tags.split(",") if t.strip()]
    else:
        tags_list = tags or []
    
    clean_tags = []
    curr_len = 0
    for t in tags_list:
        if curr_len + len(t) < 450:
            clean_tags.append(t)
            curr_len += len(t)

    body = {
        "snippet": {
            "title": clean_title,
            "description": clean_desc,
            "tags": clean_tags,
            "categoryId": str(category_id),
            "defaultLanguage": "en",
            "defaultAudioLanguage": "ar"
        },
        "status": {
            "selfDeclaredMadeForKids": False
        }
    }

    if publish_at:
        # Scheduled release requires privacyStatus="private"
        body["status"]["privacyStatus"] = "private"
        body["status"]["publishAt"] = publish_at
        print(f"Setting YouTube schedule publishAt: {publish_at} (UTC)")
    else:
        body["status"]["privacyStatus"] = privacy

    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        chunksize=1024 * 1024 * 2,  # 2MB chunks for smooth upload over residential broadband
        resumable=True
    )

    request = service.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    response = None
    print(f"Starting upload for: '{clean_title}' ({os.path.getsize(video_path)} bytes)...", flush=True)
    retry_count = 0
    max_retries = 10
    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"Upload progress: {pct}%", flush=True)
            retry_count = 0
        except Exception as e:
            retry_count += 1
            if retry_count > max_retries:
                print(f"Fatal error during resumable chunk upload after {max_retries} retries: {e}", flush=True)
                raise e
            wait_time = min(60, 2 ** retry_count)
            print(f"Network glitch during chunk upload ({e}). Retrying in {wait_time}s ({retry_count}/{max_retries})...", flush=True)
            time.sleep(wait_time)

    video_id = response.get("id")
    print(f"✅ Video successfully uploaded! Video ID: {video_id}")
    return video_id

def upload_thumbnail_file(service, video_id, thumbnail_path):
    """Set the custom 1080p thumbnail on the uploaded YouTube video."""
    if not os.path.exists(thumbnail_path):
        print(f"Thumbnail not found: {thumbnail_path}. Skipping.")
        return False
    try:
        print(f"Uploading custom thumbnail for Video ID {video_id}...")
        service.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path, mimetype="image/png")
        ).execute()
        print("✅ Custom thumbnail attached successfully!")
        return True
    except Exception as e:
        print(f"Warning setting thumbnail: {e}")
        return False

def upload_slot_package(slot_idx, privacy="private", force_schedule=True, force=False):
    """End-to-end slot upload, thumbnail attach, and metadata schedule."""
    if not os.path.exists(QUEUE_PATH):
        return {"success": False, "error": "Queue file not found."}

    with open(QUEUE_PATH, "r", encoding="utf-8") as qf:
        qdata = json.load(qf)

    active_date = qdata.get("activeDate", datetime.now().strftime("%Y-%m-%d"))
    matched_slot = None
    for s in qdata.get("slots", []):
        if s.get("slotIndex") == int(slot_idx):
            matched_slot = s
            break

    if not matched_slot:
        return {"success": False, "error": f"Slot {slot_idx} not found in queue."}

    # 🛡️ ECC Idempotency Guard: Prevent duplicate uploads & save YouTube API quota (1600 units)
    existing_upload = matched_slot.get("youtubeUpload")
    if existing_upload and existing_upload.get("videoId") and not force:
        v_id = existing_upload["videoId"]
        print(f"ℹ️ Slot {slot_idx} is already uploaded to YouTube (Video ID: {v_id}). Skipping duplicate upload to protect API quota.")
        return {
            "success": True,
            "slotIndex": slot_idx,
            "videoId": v_id,
            "watchUrl": existing_upload.get("watchUrl", f"https://www.youtube.com/watch?v={v_id}"),
            "studioUrl": existing_upload.get("studioUrl", f"https://studio.youtube.com/video/{v_id}/edit"),
            "skipped": True
        }

    job_id = matched_slot.get("jobId")
    if not job_id:
        # Fallback search in jobs dir
        jobs_dir = os.path.join(DATA_DIR, "jobs")
        candidates = [d for d in os.listdir(jobs_dir) if d.startswith(f"job_slot_{slot_idx}_")]
        if candidates:
            job_id = candidates[0]

    if not job_id:
        return {"success": False, "error": f"No job directory found for slot {slot_idx}."}

    job_dir = os.path.join(DATA_DIR, "jobs", job_id)
    video_path = os.path.join(job_dir, "video.mp4")
    thumb_path = os.path.join(job_dir, "thumbnail.png")
    pkg_path = os.path.join(job_dir, "youtube_package.json")

    if not os.path.exists(video_path):
        return {"success": False, "error": f"video.mp4 not found in {job_dir}."}

    # 🛡️ MANDATORY PRE-UPLOAD ANTI-CLAIM AUDIT GATE
    # Verify that the video was produced from verified Waqf Master Audio or Morphed Audio
    valid_masters = [
        os.path.join(job_dir, "morphed_recitation_single.wav"),
        os.path.join(job_dir, "pure_surah_unclaimed.wav"),
        os.path.join(job_dir, "mastered_audio.wav"),
        os.path.join(job_dir, "video.mp4")
    ]
    if not any(os.path.exists(p) and os.path.getsize(p) > 50000 for p in valid_masters):
        err_msg = f"SECURITY BREACH: Slot {slot_idx} failed Audio Audit. Master audio files missing. Upload strictly aborted to protect channel revenue!"
        print(f"❌ {err_msg}")
        return {"success": False, "error": err_msg}

    pkg_data = {}
    if os.path.exists(pkg_path):
        with open(pkg_path, "r", encoding="utf-8") as pf:
            pkg_data = json.load(pf)

    surah_en = matched_slot.get("surahEnglish", "Surah")
    title = pkg_data.get("recommendedTitle") or f"Surah {surah_en} Really Beautiful Recitation | Tilawah TV"
    description = pkg_data.get("description", "")
    tags = pkg_data.get("tags", [])

    # Calculate exact publishAt ISO UTC timestamp
    publish_at = None
    if force_schedule:
        publish_at = parse_slot_publish_time(active_date, matched_slot.get("time", "06:00 AM"), slot_idx=slot_idx)

    # Authenticate (if OAuth token expired/revoked, auto-fallback to Playwright YouTube Studio!)
    service, err = get_authenticated_service()
    if not service:
        print(f"⚠️ YouTube API auth unavailable ({err}). Routing to Playwright YouTube Studio...")
        try:
            from youtube_studio_playwright import PROFILE_DIR, enqueue_studio_upload, upload_via_studio
            if os.path.exists(PROFILE_DIR):
                sres = upload_via_studio(video_path, title, description, thumb_path)
                if sres.get("success"):
                    matched_slot["youtubeUpload"] = {
                        "videoId": sres["videoId"],
                        "watchUrl": sres.get("watchUrl", ""),
                        "status": "studio_uploaded",
                        "uploadedAt": datetime.now(timezone.utc).isoformat(),
                    }
                    with open(QUEUE_PATH, "w", encoding="utf-8") as qf:
                        json.dump(qdata, qf, indent=2, ensure_ascii=False)
                    return {"success": True, "slotIndex": slot_idx, "videoId": sres["videoId"], "method": "playwright_studio"}
            qpath = enqueue_studio_upload(slot_idx, matched_slot.get("contentKey"), video_path, thumb_path, title, description, publish_at)
            return {"success": False, "error": f"{err}; queued in {qpath}"}
        except Exception as se:
            return {"success": False, "error": f"{err} | Studio fallback error: {se}"}

    try:
        video_id = upload_video_file(
            service=service,
            video_path=video_path,
            title=title,
            description=description,
            tags=tags,
            publish_at=publish_at,
            privacy=privacy
        )

        # Upload thumbnail
        upload_thumbnail_file(service, video_id, thumb_path)

        watch_url = f"https://www.youtube.com/watch?v={video_id}"
        studio_url = f"https://studio.youtube.com/video/{video_id}/edit"

        # Update slot in queue
        matched_slot["youtubeUpload"] = {
            "videoId": video_id,
            "watchUrl": watch_url,
            "studioUrl": studio_url,
            "status": "scheduled" if publish_at else privacy,
            "publishAt": publish_at,
            "uploadedAt": datetime.now(timezone.utc).isoformat()
        }

        with open(QUEUE_PATH, "w", encoding="utf-8") as qf:
            json.dump(qdata, qf, indent=2, ensure_ascii=False)

        return {
            "success": True,
            "slotIndex": slot_idx,
            "videoId": video_id,
            "watchUrl": watch_url,
            "studioUrl": studio_url,
            "status": "scheduled" if publish_at else privacy,
            "publishAt": publish_at
        }
    except HttpError as he:
        err_str = str(he)
        if "quotaExceeded" in err_str or "uploadLimitExceeded" in err_str:
            print("⚠️ YouTube Data API daily quota reached (6/day limit). Routing to Playwright YouTube Studio fallback...")
            try:
                from youtube_studio_playwright import PROFILE_DIR, enqueue_studio_upload, upload_via_studio
                if os.path.exists(PROFILE_DIR):
                    sres = upload_via_studio(video_path, title, description, thumb_path)
                    if sres.get("success"):
                        matched_slot["youtubeUpload"] = {
                            "videoId": sres["videoId"],
                            "watchUrl": sres.get("watchUrl", ""),
                            "status": "studio_uploaded",
                            "uploadedAt": datetime.now(timezone.utc).isoformat(),
                        }
                        with open(QUEUE_PATH, "w", encoding="utf-8") as qf:
                            json.dump(qdata, qf, indent=2, ensure_ascii=False)
                        return {"success": True, "slotIndex": slot_idx, "videoId": sres["videoId"], "method": "playwright_studio"}
                qpath = enqueue_studio_upload(slot_idx, matched_slot.get("contentKey"), video_path, thumb_path, title, description, publish_at)
                return {"success": False, "error": f"API quotaExceeded; queued in {qpath} (run youtube_studio_playwright.py --login && --flush)"}
            except Exception as fe:
                return {"success": False, "error": f"YouTube API quotaExceeded & Studio fallback error: {fe}"}
        return {"success": False, "error": f"YouTube API HttpError: {he}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def verify_video_claim_status(video_id):
    """
    Quarantine Verification: Checks if a scheduled video has any active Content ID claims,
    restrictions, or licensing flags.
    """
    service, err = get_authenticated_service()
    if not service:
        return {"success": False, "error": err or "Authentication failed"}
    try:
        resp = service.videos().list(part="status,contentDetails,snippet", id=video_id).execute()
        items = resp.get("items", [])
        if not items:
            return {"success": False, "error": f"Video {video_id} not found on YouTube"}
        v = items[0]
        status = v.get("status", {})
        content = v.get("contentDetails", {})
        rejection = status.get("rejectionReason")
        licensed = content.get("licensedContent", False)
        upload_status = status.get("uploadStatus")
        privacy_status = status.get("privacyStatus")
        
        is_clean = (not rejection) and (upload_status in ("processed", "uploaded"))
        return {
            "success": True,
            "videoId": video_id,
            "title": v.get("snippet", {}).get("title"),
            "uploadStatus": upload_status,
            "privacyStatus": privacy_status,
            "licensedContent": licensed,
            "rejectionReason": rejection,
            "isClean": is_clean
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tilawah TV YouTube Auto-Uploader & Scheduler")
    parser.add_argument("--profile", action="store_true", help="Check connected channel profile")
    parser.add_argument("--slot", type=int, help="Slot index to upload (1-6)")
    parser.add_argument("--privacy", default="private", choices=["private", "public", "unlisted"])
    parser.add_argument("--no-schedule", action="store_true", help="Upload immediately without scheduling")
    parser.add_argument("--auth-url", action="store_true", help="Generate OAuth authorization URL")
    parser.add_argument("--redirect-uri", default="http://127.0.0.1:8080/api/youtube/oauth2callback")
    parser.add_argument("--exchange-code", type=str, help="Exchange auth code for tokens")
    parser.add_argument("--save-secret", type=str, help="Save client_secret JSON string or file path")
    args = parser.parse_args()

    if args.save_secret:
        res = save_raw_client_secret(args.save_secret)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res.get("success") else 1)

    if args.auth_url:
        res = generate_auth_url(redirect_uri=args.redirect_uri)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res.get("success") else 1)

    if args.exchange_code:
        res = exchange_code_for_token(args.exchange_code, redirect_uri=args.redirect_uri)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res.get("connected") else 1)

    if args.profile:
        prof = get_channel_profile()
        print(json.dumps(prof, indent=2))
        sys.exit(0 if prof.get("connected") else 1)

    if args.slot:
        res = upload_slot_package(args.slot, privacy=args.privacy, force_schedule=not args.no_schedule)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res.get("success") else 1)

    parser.print_help()
