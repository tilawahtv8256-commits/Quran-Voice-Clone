import os
import sys
import json
import urllib.request
import subprocess
import base64
from playwright.sync_api import sync_playwright

ffmpeg_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
ffprobe_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"
job_dir = "data/jobs/job_8c9e7ecff789"
frames_dir = os.path.join(job_dir, "frames_perfect")
os.makedirs(frames_dir, exist_ok=True)

with open("naba_exact_timings.json", "r") as f:
    timings = json.load(f)

# Fetch Surah 78 Uthmani text and Sahih International translation
url_ar = "https://api.alquran.cloud/v1/surah/78/quran-uthmani"
req = urllib.request.Request(url_ar, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    data_ar = json.loads(resp.read().decode("utf-8"))["data"]["ayahs"]

url_en = "https://api.alquran.cloud/v1/surah/78/en.sahih"
req = urllib.request.Request(url_en, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req) as resp:
    data_en = json.loads(resp.read().decode("utf-8"))["data"]["ayahs"]

def to_arabic_num(num):
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    return "".join(arabic_digits[int(d)] for d in str(num))

logo_path = "tilawah_logo.png"
with open(logo_path, "rb") as lf:
    logo_b64 = base64.b64encode(lf.read()).decode("utf-8")

slides = []
# 0. Bismillah
b_dur = timings[0]["duration"]
slides.append({
    "id": "sl_00_bismillah",
    "ar": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ",
    "en": "In the name of Allah, the Entirely Merciful, the Especially Merciful.",
    "counter": "Bismillah",
    "duration": b_dur
})

# 1..40 Ayahs
for i in range(1, 41):
    ar_text = data_ar[i-1]["text"].replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "").strip()
    en_text = data_en[i-1]["text"].strip()
    
    # Format English translation naturally in sentence case with period
    if en_text and not en_text.endswith("."):
        en_text += "."
    
    num_ar = to_arabic_num(i)
    full_ar = f"{ar_text} <span class='ayah-marker'>﴿{num_ar}﴾</span>"
    dur = timings[i]["duration"]

    slides.append({
        "id": f"sl_{i:02d}",
        "ar": full_ar,
        "en": en_text,
        "counter": f"Ayah {i}",
        "duration": dur
    })

total_dur = sum(s["duration"] for s in slides)
print(f"Prepared {len(slides)} slides with exact durations. Total time: {total_dur:.3f}s")

css = """
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    width: 1920px;
    height: 1080px;
    background-color: #080301;
    background-image: 
      radial-gradient(circle at 50% 42%, rgba(255, 120, 20, 0.42) 0%, rgba(200, 60, 0, 0.22) 32%, rgba(100, 25, 0, 0.08) 58%, transparent 75%),
      radial-gradient(circle at 82% 16%, rgba(255, 200, 80, 0.25) 0%, rgba(180, 80, 10, 0.1) 40%, transparent 65%),
      radial-gradient(circle at 50% 50%, #160803 0%, #0c0402 55%, #050100 100%);
    color: #ffffff;
    font-family: 'Montserrat', sans-serif;
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
  }
  .cosmic-glow {
    position: absolute;
    top: 25%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 900px;
    height: 550px;
    background: radial-gradient(ellipse at center, rgba(255, 140, 20, 0.35) 0%, rgba(220, 70, 0, 0.15) 45%, transparent 70%);
    filter: blur(50px);
    pointer-events: none;
  }
  .vignette {
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 50% 48%, transparent 40%, rgba(0,0,0,0.65) 75%, rgba(0,0,0,0.92) 100%);
    pointer-events: none;
  }
  .channel-logo {
    position: absolute;
    top: 45px;
    left: 65px;
    width: 82px;
    height: 92px;
    object-fit: contain;
    border-radius: 8px;
    border: 1.5px solid rgba(255, 255, 255, 0.5);
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.9), 0 0 12px rgba(255, 255, 255, 0.2);
  }
  .surah-header {
    position: absolute;
    top: 45px;
    right: 75px;
    display: flex;
    flex-direction: column;
    align-items: center;
    filter: drop-shadow(0 4px 15px rgba(0,0,0,0.9));
  }
  .surah-name-ar {
    font-family: 'Amiri', serif;
    font-size: 54px;
    font-weight: 700;
    color: #ffffff;
    direction: rtl;
    line-height: 1.1;
    text-shadow: 0 0 25px rgba(255, 220, 150, 0.7), 0 2px 6px rgba(0,0,0,0.9);
  }
  .surah-name-en {
    font-family: 'Montserrat', sans-serif;
    font-size: 14px;
    font-weight: 800;
    letter-spacing: 4px;
    color: #ffffff;
    text-transform: uppercase;
    margin-top: 2px;
    text-shadow: 0 2px 6px rgba(0,0,0,0.9);
  }
  .recitation-container {
    width: 1550px;
    text-align: center;
    z-index: 2;
    padding: 0 40px;
    display: flex;
    flex-direction: column;
    align-items: center;
    margin-top: -20px;
  }
  .arabic-verse {
    font-family: 'Amiri', serif;
    font-size: 64px;
    line-height: 1.8;
    color: #ffffff;
    direction: rtl;
    font-weight: 700;
    text-shadow: 0 4px 25px rgba(0, 0, 0, 0.95), 0 0 25px rgba(255, 255, 255, 0.25);
    margin-bottom: 22px;
  }
  .ayah-marker {
    display: inline-block;
    margin-right: 12px;
    color: #f7e2a9;
    font-family: 'Amiri', serif;
    font-size: 54px;
    filter: drop-shadow(0 2px 8px rgba(0,0,0,0.9));
  }
  .translation-verse {
    font-family: 'Montserrat', sans-serif;
    font-size: 32px;
    font-weight: 600;
    line-height: 1.5;
    color: #ffffff;
    text-shadow: 0 3px 15px rgba(0, 0, 0, 0.95), 0 1px 3px rgba(0,0,0,0.9);
    max-width: 1300px;
    letter-spacing: 0.5px;
  }
  .ayah-counter {
    position: absolute;
    bottom: 55px;
    font-family: 'Great Vibes', cursive;
    font-size: 52px;
    color: #f7e7c4;
    text-shadow: 0 3px 15px rgba(0,0,0,0.9), 0 0 15px rgba(247, 231, 196, 0.3);
    z-index: 2;
  }
"""

print("Rendering 41 frames with Playwright...")
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    for s in slides:
        html = f"""<!DOCTYPE html>
        <html>
        <head>
          <meta charset='UTF-8'>
          <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@500;600;700;800&family=Great+Vibes&display=swap' rel='stylesheet'>
          <style>{css}</style>
        </head>
        <body>
          <div class='cosmic-glow'></div>
          <div class='vignette'></div>
          <img src='data:image/png;base64,{logo_b64}' class='channel-logo' alt='Tilawah TV' />
          <div class='surah-header'>
            <div class='surah-name-ar'>سُورَةُ النَّبَإِ</div>
            <div class='surah-name-en'>SURAH AN-NABA</div>
          </div>
          <div class='recitation-container'>
            <div class='arabic-verse'>{s['ar']}</div>
            <div class='translation-verse'>{s['en']}</div>
          </div>
          <div class='ayah-counter'>{s['counter']}</div>
        </body>
        </html>"""
        page.set_content(html, wait_until="networkidle")
        page.screenshot(path=os.path.join(frames_dir, f"{s['id']}.png"))
    browser.close()

print("All 41 frames rendered successfully!")

concat_file = "concat_naba_perfect_sync.txt"
with open(concat_file, "w", encoding="utf-8") as f:
    for s in slides:
        f_path = os.path.join(frames_dir, f"{s['id']}.png").replace("\\", "/")
        f.write(f"file '{f_path}'\nduration {s['duration']}\n")
    last_f = os.path.join(frames_dir, f"{slides[-1]['id']}.png").replace("\\", "/")
    f.write(f"file '{last_f}'\n")

audio_wav = os.path.join(job_dir, "audio.wav")
output_video = os.path.join(job_dir, "video.mp4")

cmd = [
    ffmpeg_exe,
    "-y",
    "-f", "concat",
    "-safe", "0",
    "-i", concat_file,
    "-i", audio_wav,
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "192k",
    "-t", str(total_dur),
    output_video
]

print("Compiling video with FFmpeg...")
res = subprocess.run(cmd, capture_output=True, text=True)
print("FFmpeg return code:", res.returncode)
if os.path.exists(concat_file):
    os.remove(concat_file)

print("Done! Perfect millisecond-synced video rendered to", output_video)
