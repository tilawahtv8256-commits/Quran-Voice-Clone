import hashlib
import os
import subprocess
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")
VIDEO_BGS_DIR = os.path.join(ASSETS_DIR, "video_bgs")
THUMB_BGS_DIR = os.path.join(ASSETS_DIR, "thumbnail_bgs")


def find_ffmpeg():
    if os.environ.get("FFMPEG_PATH") and os.path.exists(os.environ["FFMPEG_PATH"]):
        return os.environ["FFMPEG_PATH"]
    win_local = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    if os.path.exists(win_local):
        return win_local
    import shutil
    w = shutil.which("ffmpeg")
    return w if w else "ffmpeg"


FFMPEG_EXE = find_ffmpeg()

MOTION_PROFILES = [
    {
        "zoom_expr": "1.05+0.04*cos(2*PI*on/450)",
        "x_expr": "iw/2-(iw/zoom/2)+20*sin(2*PI*on/450)",
        "y_expr": "ih/2-(ih/zoom/2)+10*sin(4*PI*on/450)",
    },
    {
        "zoom_expr": "1.06+0.04*cos(2*PI*on/450)",
        "x_expr": "iw/2-(iw/zoom/2)-20*sin(2*PI*on/450)",
        "y_expr": "ih/2-(ih/zoom/2)+12*cos(2*PI*on/450)",
    },
    {
        "zoom_expr": "1.05+0.04*sin(2*PI*on/450)",
        "x_expr": "iw/2-(iw/zoom/2)+15*cos(2*PI*on/450)",
        "y_expr": "ih/2-(ih/zoom/2)+15*sin(2*PI*on/450)",
    },
    {
        "zoom_expr": "1.05+0.03*cos(2*PI*on/450)",
        "x_expr": "iw/2-(iw/zoom/2)+18*sin(2*PI*on/450)",
        "y_expr": "ih/2-(ih/zoom/2)-10*sin(2*PI*on/450)",
    },
]

LOOPS_CONFIG = {
    "nature_particles": {
        "source_img": "bg_golden_peaks.jpg",
        "output_mp4": "nature_particles_loop.mp4",
        "duration": 15,
        **MOTION_PROFILES[0],
    },
    "night_moon": {
        "source_img": "bg_night_stars.jpg",
        "output_mp4": "night_moon_loop.mp4",
        "duration": 15,
        **MOTION_PROFILES[1],
    },
    "two_oceans": {
        "source_img": "bg_deep_ocean.jpg",
        "output_mp4": "two_oceans_loop.mp4",
        "duration": 15,
        **MOTION_PROFILES[2],
    },
    "rain_sleep": {
        "source_img": "bg_ocean_mountains.jpg",
        "output_mp4": "rain_sleep_loop.mp4",
        "duration": 15,
        **MOTION_PROFILES[3],
    },
    "morning_barakah": {
        "source_img": "bg_morning_01.jpg",
        "output_mp4": "morning_barakah_loop.mp4",
        "duration": 15,
        **MOTION_PROFILES[0],
    },
}


def generate_loop_for_image(image_filename, duration=15, force=False):
    """Generate/cache a seamless 15s 1080p Ken Burns motion loop for ANY image in assets/thumbnail_bgs."""
    os.makedirs(VIDEO_BGS_DIR, exist_ok=True)
    if not image_filename:
        return None
    src_img = os.path.join(THUMB_BGS_DIR, image_filename)
    if not os.path.exists(src_img):
        print(f"Warning: Source image {src_img} not found.")
        return None

    stem = os.path.splitext(image_filename)[0]
    out_path = os.path.join(VIDEO_BGS_DIR, f"{stem}_loop.mp4")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 100000 and not force:
        return out_path

    prof_idx = int(hashlib.md5(image_filename.encode("utf-8")).hexdigest(), 16) % len(MOTION_PROFILES)
    prof = MOTION_PROFILES[prof_idx]
    fps = 30
    total_frames = duration * fps

    vf = (
        f"scale=2160:1215:force_original_aspect_ratio=increase,crop=2160:1215,"
        f"zoompan=z='{prof['zoom_expr']}':"
        f"x='{prof['x_expr']}':"
        f"y='{prof['y_expr']}':"
        f"d={total_frames}:s=1920x1080:fps={fps}"
    )

    cmd = [
        FFMPEG_EXE, "-y",
        "-loop", "1", "-i", src_img,
        "-vf", vf,
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-profile:v", "high",
        "-pix_fmt", "yuv420p",
        out_path,
    ]

    print(f"Generating 15s seamless cinematic video loop for '{image_filename}'...")
    t0 = time.time()
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and os.path.exists(out_path):
        print(f"✅ Generated {os.path.basename(out_path)} ({os.path.getsize(out_path)} bytes) in {round(time.time() - t0, 1)}s")
        return out_path
    print(f"Error generating loop for {image_filename}: {res.stderr[-300:]}")
    return None


def generate_loop(preset_key, force=False, image_filename=None):
    if image_filename:
        return generate_loop_for_image(image_filename, force=force)
    cfg = LOOPS_CONFIG.get(preset_key)
    if not cfg:
        return None
    src_img = cfg["source_img"]
    if not os.path.exists(os.path.join(THUMB_BGS_DIR, src_img)):
        src_img = "bg_golden_peaks.jpg"
    return generate_loop_for_image(src_img, duration=cfg["duration"], force=force)


def ensure_all_video_loops():
    paths = {}
    if os.path.exists(THUMB_BGS_DIR):
        for fname in sorted(os.listdir(THUMB_BGS_DIR)):
            if fname.lower().endswith((".jpg", ".jpeg", ".png")):
                p = generate_loop_for_image(fname)
                if p:
                    paths[fname] = p
    return paths


if __name__ == "__main__":
    ensure_all_video_loops()
