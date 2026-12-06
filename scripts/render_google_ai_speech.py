import os
import sys
import json
import subprocess
import base64
from playwright.sync_api import sync_playwright

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"

def render_google_ai_video(master_wav, work_dir):
    os.makedirs(work_dir, exist_ok=True)
    frames_dir = os.path.join(work_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)

    # Surah An-Nasr synchronized slides
    slides = [
        {
            "id": "slide_0_bismillah",
            "ar": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ",
            "en": "In the name of Allah, the Entirely Merciful, the Especially Merciful.",
            "counter": "Bismillah • The Opening",
            "duration": 4.43
        },
        {
            "id": "slide_1_ayah1",
            "ar": "إِذَا جَاۤءَ نَصۡرُ ٱللَّهِ وَٱلۡفَتۡحُ <span style='color:#f5b82e;font-size:0.85em;'>﴿١﴾</span>",
            "en": "When the victory of Allah has come and the conquest,",
            "counter": "Ayah 1 of 3",
            "duration": 5.20
        },
        {
            "id": "slide_2_ayah2",
            "ar": "وَرَأَیۡتَ ٱلنَّاسَ یَدۡخُلُونَ فِی دِینِ ٱللَّهِ أَفۡوَاجࣰا <span style='color:#f5b82e;font-size:0.85em;'>﴿٢﴾</span>",
            "en": "And you see the people entering into the religion of Allah in multitudes,",
            "counter": "Ayah 2 of 3",
            "duration": 6.96
        },
        {
            "id": "slide_3_ayah3",
            "ar": "فَسَبِّحۡ بِحَمۡدِ رَبِّكَ وَٱسۡتَغۡفِرۡهُۚ إِنَّهُۥ كَانَ تَوَّابَۢا <span style='color:#f5b82e;font-size:0.85em;'>﴿٣﴾</span>",
            "en": "Then exalt [Him] with praise of your Lord and ask forgiveness of Him. Indeed, He is ever Accepting of repentance.",
            "counter": "Ayah 3 of 3",
            "duration": 8.58
        }
    ]

    logo_file = "tilawah_logo.png"
    if os.path.exists(logo_file):
        with open(logo_file, "rb") as lf:
            logo_b64 = base64.b64encode(lf.read()).decode("utf-8")
        logo_html = f"<img src='data:image/png;base64,{logo_b64}' class='channel-logo' alt='Tilawah TV' />"
    else:
        logo_html = "<div class='channel-logo-text'>TILAWAH TV</div>"

    css = """
      * { margin: 0; padding: 0; box-sizing: border-box; }
      body {
        width: 1920px;
        height: 1080px;
        background-color: #070301;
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
        width: 110px;
        height: 122px;
        object-fit: contain;
        border-radius: 10px;
        border: 2px solid rgba(255, 255, 255, 0.6);
        box-shadow: 0 8px 25px rgba(0, 0, 0, 0.95), 0 0 16px rgba(255, 255, 255, 0.25);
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
        font-size: 56px;
        font-weight: 700;
        color: #ffffff;
        direction: rtl;
        line-height: 1.1;
        text-shadow: 0 0 25px rgba(255, 220, 150, 0.7), 0 2px 6px rgba(0,0,0,0.9);
      }
      .surah-name-en {
        font-family: 'Montserrat', sans-serif;
        font-size: 15px;
        font-weight: 800;
        letter-spacing: 4px;
        color: #ffffff;
        text-transform: uppercase;
        margin-top: 4px;
        text-shadow: 0 2px 6px rgba(0,0,0,0.9);
      }
      .recitation-container {
        width: 1550px;
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        z-index: 2;
        padding: 0 20px;
      }
      .arabic-verse {
        font-family: 'Amiri', serif;
        font-size: 78px;
        font-weight: 700;
        color: #ffffff;
        direction: rtl;
        line-height: 1.7;
        margin-bottom: 35px;
        text-shadow: 0 0 35px rgba(255, 225, 140, 0.75), 0 4px 12px rgba(0,0,0,0.95);
      }
      .translation-verse {
        font-family: 'Montserrat', sans-serif;
        font-size: 32px;
        font-weight: 600;
        color: #f7e7c4;
        line-height: 1.5;
        letter-spacing: 0.8px;
        max-width: 1350px;
        text-shadow: 0 2px 8px rgba(0,0,0,0.9);
      }
      .ayah-counter {
        position: absolute;
        bottom: 50px;
        font-size: 17px;
        font-weight: 700;
        letter-spacing: 5px;
        color: rgba(255, 255, 255, 0.75);
        text-transform: uppercase;
        text-shadow: 0 2px 8px rgba(0,0,0,0.9);
      }
    """

    base_html = f"""<!DOCTYPE html>
    <html>
    <head>
      <meta charset='UTF-8'>
      <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@500;600;700;800&display=swap' rel='stylesheet'>
      <style>{css}</style>
    </head>
    <body>
      <div class='cosmic-glow'></div>
      <div class='vignette'></div>
      {logo_html}
      <div class='surah-header'>
        <div class='surah-name-ar'>سُورَةُ النَّصْرِ</div>
        <div class='surah-name-en'>SURAH AN-NASR</div>
      </div>
      <div class='recitation-container'>
        <div class='arabic-verse' id='ar-text'></div>
        <div class='translation-verse' id='en-text'></div>
      </div>
      <div class='ayah-counter' id='counter-text'></div>
    </body>
    </html>"""

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.set_content(base_html, wait_until="networkidle")
        for s in slides:
            page.evaluate(f"""() => {{
                document.getElementById('ar-text').innerHTML = {json.dumps(s['ar'])};
                document.getElementById('en-text').innerText = {json.dumps(s['en'])};
                document.getElementById('counter-text').innerText = {json.dumps(s['counter'])};
            }}""")
            page.screenshot(path=os.path.join(frames_dir, f"{s['id']}.png"))
        browser.close()

    concat_file = os.path.join(work_dir, "concat.txt")
    with open(concat_file, "w", encoding="utf-8") as f:
        for s in slides:
            fp = os.path.join(frames_dir, f"{s['id']}.png").replace("\\", "/")
            f.write(f"file '{fp}'\nduration {s['duration']}\n")
        last_fp = os.path.join(frames_dir, f"{slides[-1]['id']}.png").replace("\\", "/")
        f.write(f"file '{last_fp}'\n")

    video_out = os.path.join(work_dir, "video.mp4")
    cmd = [
        FFMPEG_EXE, "-y",
        "-f", "concat", "-safe", "0", "-i", concat_file,
        "-i", master_wav,
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-t", "25.17",
        video_out
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    print("Video rendered code:", res.returncode, "Size:", os.path.getsize(video_out) if os.path.exists(video_out) else 0)

    # Write job.json so API server and frontend see it
    job_json = {
        "id": "job_google_ai_nasr",
        "title": "Surah An-Nasr (110)",
        "surahNumber": 110,
        "ayahStart": 1,
        "ayahEnd": 3,
        "status": "completed",
        "reviewState": "approved",
        "reviewerName": "Google AI Qari Studio Mastered",
        "audioUrl": "/api/data/jobs/job_google_ai_nasr/audio.wav",
        "videoUrl": "/api/data/jobs/job_google_ai_nasr/video.mp4",
        "thumbnailUrl": "/api/data/jobs/job_google_ai_nasr/thumbnail.png",
        "createdAt": "2026-11-15T12:55:00.000Z"
    }
    with open(os.path.join(work_dir, "job.json"), "w", encoding="utf-8") as jf:
        json.dump(job_json, jf, indent=2)

    # Copy audio to job folder
    job_audio = os.path.join(work_dir, "audio.wav")
    with open(master_wav, "rb") as sf, open(job_audio, "wb") as df:
        df.write(sf.read())

    # Generate YouTube package & photographic thumbnail
    sys.path.insert(0, os.path.dirname(__file__))
    from generate_youtube_package import generate_youtube_package
    generate_youtube_package("job_google_ai_nasr", reciter_name="Google AI Qari Studio")

if __name__ == "__main__":
    master_wav = os.path.abspath("surah_nasr_google_ai_mastered.wav")
    work_dir = os.path.abspath("data/jobs/job_google_ai_nasr")
    render_google_ai_video(master_wav, work_dir)
