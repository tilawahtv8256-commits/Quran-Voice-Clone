import argparse
import json
import os
import sys
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
PROFILE_DIR = os.path.join(DATA_DIR, "yt_studio_profile")
STATE_PATH = os.path.join(DATA_DIR, "yt_studio_state.json")
STUDIO_QUEUE_PATH = os.path.join(DATA_DIR, "studio_upload_queue.json")
DESKTOP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"


def has_studio_session():
    return os.path.exists(STATE_PATH) or os.path.exists(PROFILE_DIR)


def export_studio_state():
    """Export lightweight storage_state JSON from local YouTube Studio profile for Docker headless upload."""
    if not os.path.exists(PROFILE_DIR):
        print("Profile not found. Run --login first.")
        return False
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            ctx = p.chromium.launch_persistent_context(PROFILE_DIR, channel="msedge", headless=True)
        except Exception:
            ctx = p.chromium.launch_persistent_context(PROFILE_DIR, headless=True)
        try:
            ctx.storage_state(path=STATE_PATH)
        finally:
            ctx.close()
    print(f"Exported YouTube Studio storage state -> {STATE_PATH}")
    return True


def enqueue_studio_upload(slot_idx, content_key, video_path, thumb_path, title, description, publish_at=None):
    os.makedirs(DATA_DIR, exist_ok=True)
    queue = {"items": []}
    if os.path.exists(STUDIO_QUEUE_PATH):
        try:
            with open(STUDIO_QUEUE_PATH, "r", encoding="utf-8") as f:
                queue = json.load(f)
        except Exception:
            pass
    items = queue.setdefault("items", [])
    if any(x.get("videoPath") == video_path and x.get("status") != "uploaded" for x in items):
        return STUDIO_QUEUE_PATH
    items.append({
        "slotIndex": slot_idx,
        "contentKey": content_key,
        "videoPath": video_path,
        "thumbPath": thumb_path,
        "title": title,
        "description": description,
        "publishAt": publish_at,
        "status": "pending",
        "queuedAt": datetime.utcnow().isoformat() + "Z",
    })
    with open(STUDIO_QUEUE_PATH, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)
    return STUDIO_QUEUE_PATH


def login_youtube_studio():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed. Run: pip install playwright && playwright install chromium")
        return False

    os.makedirs(PROFILE_DIR, exist_ok=True)
    print(f"Opening YouTube Studio login window using persistent profile: {PROFILE_DIR}")
    print("Sign in to your YouTube channel, then close the browser window when done.")
    with sync_playwright() as p:
        launch_kw = {
            "headless": False,
            "ignore_default_args": ["--enable-automation"],
            "args": ["--disable-blink-features=AutomationControlled"],
        }
        ctx = None
        for ch in ("msedge", "chrome", None):
            try:
                kw = dict(launch_kw)
                if ch:
                    kw["channel"] = ch
                ctx = p.chromium.launch_persistent_context(PROFILE_DIR, **kw)
                break
            except Exception:
                continue
        if not ctx:
            print("Failed to launch browser.")
            return False
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://studio.youtube.com", wait_until="domcontentloaded")
        import time
        deadline = time.time() + 300
        while time.time() < deadline:
            try:
                cur_url = page.url or ""
                if "studio.youtube.com/channel/" in cur_url:
                    page.wait_for_timeout(3000)
                    break
            except Exception:
                break
            time.sleep(2)
        ctx.close()
    print("YouTube Studio profile saved.")
    return True


def inspect_studio_restrictions(limit=15, headless=False):
    """Read video titles and Restrictions column ('None' vs 'Copyright') from YouTube Studio Content."""
    if not os.path.exists(PROFILE_DIR):
        return {"success": False, "error": "YouTube Studio profile not initialized."}
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"success": False, "error": "Playwright not installed."}

    with sync_playwright() as p:
        try:
            ctx = p.chromium.launch_persistent_context(PROFILE_DIR, channel="msedge", headless=headless)
        except Exception:
            ctx = p.chromium.launch_persistent_context(PROFILE_DIR, headless=headless)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=45_000)
            page.wait_for_timeout(4000)
            if "accounts.google.com" in page.url:
                return {"success": False, "error": "YouTube Studio session expired."}
            # Navigate to Content tab
            content_nav = page.locator("a[href*='/videos'], #menu-item-1").first
            if content_nav.is_visible():
                content_nav.click()
                page.wait_for_timeout(4000)
            rows = page.locator("ytcp-video-row")
            count = min(rows.count(), limit)
            items = []
            for i in range(count):
                row = rows.nth(i)
                title_el = row.locator("#video-title").first
                rest_el = row.locator(".restrictions-cell, #restrictions-text, [id*='restriction']").first
                title = title_el.inner_text().strip() if title_el.count() > 0 else ""
                rest = rest_el.inner_text().strip() if rest_el.count() > 0 else row.inner_text()
                items.append({"title": title, "restrictions": rest})
            return {"success": True, "items": items}
        finally:
            ctx.close()


def upload_via_studio(video_path, title, description="", thumb_path=None, headless=True, privacy="PUBLIC"):
    """
    Browser-based YouTube Studio uploader (bypasses 1,600-unit/upload YouTube Data API v3 quota).
    Supports headless Docker execution via data/yt_studio_state.json (YT_STUDIO_STATE secret)
    or local persistent profile (data/yt_studio_profile).
    """
    if not has_studio_session():
        return {"success": False, "error": "YouTube Studio session missing. Run --login && --export-state."}
    if not os.path.exists(video_path):
        return {"success": False, "error": f"Video file not found: {video_path}"}

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"success": False, "error": "Playwright package not installed in this Python env."}

    with sync_playwright() as p:
        browser = None
        if os.path.exists(STATE_PATH):
            browser = p.chromium.launch(
                headless=headless,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            ctx = browser.new_context(
                storage_state=STATE_PATH,
                user_agent=DESKTOP_UA,
                viewport={"width": 1280, "height": 900},
            )
        else:
            try:
                ctx = p.chromium.launch_persistent_context(PROFILE_DIR, channel="msedge", headless=headless, user_agent=DESKTOP_UA)
            except Exception:
                ctx = p.chromium.launch_persistent_context(PROFILE_DIR, headless=headless, user_agent=DESKTOP_UA)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=45_000)
            page.wait_for_timeout(4000)

            skip_btn = page.locator("text=SKIP TO YOUTUBE STUDIO").first
            if skip_btn.count() > 0 and skip_btn.is_visible():
                skip_btn.click()
                page.wait_for_timeout(3000)

            if "accounts.google.com" in page.url:
                return {"success": False, "error": "YouTube Studio session expired. Re-run --login."}

            # Click Create -> Upload videos
            create_btn = page.locator("#create-icon, ytcp-button#create-icon, [aria-label='Create']").first
            create_btn.click(timeout=15_000)
            page.locator("tp-yt-paper-item:has-text('Upload videos'), #text-item-0").first.click(timeout=10_000)

            # Set video file
            file_input = page.locator("input[type='file'][name='Filedata'], input[type='file']").first
            file_input.set_input_files(video_path)
            page.wait_for_timeout(4000)

            # Fill Title (clear default filename first)
            title_box = page.locator("#textbox[aria-label*='title' i], ytcp-social-suggestions-textbox #textbox").first
            title_box.wait_for(state="visible", timeout=30_000)
            title_box.click()
            title_box.press("Control+a")
            title_box.fill(title[:100])

            # Fill Description
            if description:
                desc_box = page.locator("#textbox[aria-label*='description' i], ytcp-social-suggestions-textbox #textbox").nth(1)
                if desc_box.is_visible():
                    desc_box.click()
                    desc_box.fill(description[:4900])

            # Upload thumbnail if present
            if thumb_path and os.path.exists(thumb_path):
                thumb_input = page.locator("input#file-loader[accept*='image']").first
                if thumb_input.count() > 0:
                    thumb_input.set_input_files(thumb_path)

            # Audience: Not made for kids
            not_kids = page.locator("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']").first
            if not_kids.is_visible():
                not_kids.click()

            # Step through Next -> Next -> Next (Checks -> Visibility)
            for _ in range(3):
                next_btn = page.locator("#next-button").first
                if next_btn.is_visible():
                    next_btn.click()
                    page.wait_for_timeout(1200)

            # Save as PUBLIC / PRIVATE / UNLISTED
            vis_radio = page.locator(f"tp-yt-paper-radio-button[name='{privacy.upper()}']").first
            vis_radio.wait_for(state="visible", timeout=15_000)
            vis_radio.click()

            # Wait for video upload to finish before clicking Done (up to 300s for large Long videos)
            done_btn = page.locator("#done-button").first
            done_btn.wait_for(state="visible", timeout=15_000)
            import time as _t
            dl = _t.time() + 300
            while _t.time() < dl:
                disabled = done_btn.get_attribute("disabled") is not None or done_btn.get_attribute("aria-disabled") == "true"
                prog_txt = ""
                try:
                    prog_txt = page.locator("ytcp-video-upload-progress").inner_text(timeout=500).lower()
                except Exception:
                    pass
                if not disabled and ("uploading" not in prog_txt or "100%" in prog_txt or "complete" in prog_txt or "checks" in prog_txt):
                    break
                page.wait_for_timeout(3000)

            done_btn.click(timeout=15_000)
            page.wait_for_timeout(5000)

            # Extract video link if displayed
            link_el = page.locator("a[href*='youtu.be/'], a[href*='youtube.com/watch']").first
            href = link_el.get_attribute("href") if link_el.count() > 0 else ""
            vid_id = href.split("/")[-1].split("?")[0] if href else f"studio_{int(datetime.utcnow().timestamp())}"
            return {"success": True, "videoId": vid_id, "watchUrl": href, "method": "playwright_studio"}
        finally:
            ctx.close()
            if browser:
                browser.close()


def export_edge_state():
    """Export storage_state JSON from the user's already-logged-in Windows Microsoft Edge profile."""
    edge_user_data = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "User Data")
    if not os.path.exists(edge_user_data):
        print(f"Edge User Data not found: {edge_user_data}")
        return False
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            edge_user_data,
            channel="msedge",
            headless=False,
            ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://studio.youtube.com", wait_until="domcontentloaded", timeout=30_000)
            import time as _t
            dl = _t.time() + 180
            while _t.time() < dl:
                cur_url = page.url or ""
                if "studio.youtube.com/channel/" in cur_url:
                    page.wait_for_timeout(3000)
                    break
                page.wait_for_timeout(2000)
            ctx.storage_state(path=STATE_PATH)
        finally:
            ctx.close()
    print(f"Exported Edge YouTube Studio storage state -> {STATE_PATH}")
    return True


def export_cdp_state(cdp_url="http://127.0.0.1:9222"):
    """Connect to an already-logged-in Chrome/Edge (--remote-debugging-port=9222) and export yt_studio_state.json."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(cdp_url)
        ctx = browser.contexts[0]
        ctx.storage_state(path=STATE_PATH)
        print(f"Exported YouTube Studio storage state via CDP -> {STATE_PATH}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Studio Playwright Uploader (Bypasses API Quota)")
    parser.add_argument("--login", action="store_true", help="Open browser to sign in once to YouTube Studio")
    parser.add_argument("--from-edge", action="store_true", help="Export state from already-logged-in Windows Edge")
    parser.add_argument("--export-state", action="store_true", help="Export data/yt_studio_state.json for Docker")
    parser.add_argument("--cdp", action="store_true", help="Export state from running Chrome/Edge on port 9222")
    parser.add_argument("--flush", action="store_true", help="Upload pending items from studio_upload_queue.json")
    args = parser.parse_args()

    if args.login:
        ok = login_youtube_studio()
        if ok:
            export_studio_state()
        sys.exit(0 if ok else 1)

    if args.from_edge:
        sys.exit(0 if export_edge_state() else 1)

    if args.export_state:
        sys.exit(0 if export_studio_state() else 1)

    if args.cdp:
        sys.exit(0 if export_cdp_state() else 1)

    if args.flush:
        if not os.path.exists(STUDIO_QUEUE_PATH):
            print("No studio_upload_queue.json found.")
            sys.exit(0)
        with open(STUDIO_QUEUE_PATH, "r", encoding="utf-8") as f:
            q = json.load(f)
        for item in q.get("items", []):
            if item.get("status") == "uploaded":
                continue
            res = upload_via_studio(item["videoPath"], item["title"], item.get("description", ""), item.get("thumbPath"))
            if res.get("success"):
                item["status"] = "uploaded"
                item["videoId"] = res.get("videoId")
                print(f"Uploaded via Studio: {item['title']} -> {res.get('videoId')}")
            else:
                print(f"Failed Studio upload for {item['title']}: {res.get('error')}")
        with open(STUDIO_QUEUE_PATH, "w", encoding="utf-8") as f:
            json.dump(q, f, indent=2, ensure_ascii=False)
        sys.exit(0)

    parser.print_help()
