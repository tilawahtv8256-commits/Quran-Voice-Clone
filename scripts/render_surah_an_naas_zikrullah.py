import os
import sys
import subprocess
from playwright.sync_api import sync_playwright

def generate_video():
    job_dir = "data/jobs/job_4936868aa59a"
    frames_dir = os.path.join(job_dir, "frames_v2")
    audio_path = os.path.join(job_dir, "audio.wav")
    output_video = os.path.join(job_dir, "video.mp4")
    os.makedirs(frames_dir, exist_ok=True)

    slides = [
        {
            "id": "slide_00_intro",
            "duration": 7.2,
            "ar": "أَعُوذُ بِٱللَّهِ مِنَ ٱلشَّيْطَٰنِ ٱلرَّجِيمِ<br><span style='font-size:58px;'>بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ</span>",
            "en": "IN THE NAME OF ALLAH, THE ENTIRELY MERCIFUL, THE ESPECIALLY MERCIFUL",
            "counter": "Bismillah"
        },
        {
            "id": "slide_01_ayah1",
            "duration": 5.3,
            "ar": "قُلۡ أَعُوذُ بِرَبِّ ٱلنَّاسِ",
            "en": "SAY, \"I SEEK REFUGE IN THE LORD OF MANKIND,\"",
            "counter": "Ayah 1"
        },
        {
            "id": "slide_02_ayah2",
            "duration": 4.5,
            "ar": "مَلِكِ ٱلنَّاسِ",
            "en": "THE SOVEREIGN OF MANKIND,",
            "counter": "Ayah 2"
        },
        {
            "id": "slide_03_ayah3",
            "duration": 5.0,
            "ar": "إِلَـٰهِ ٱلنَّاسِ",
            "en": "THE GOD OF MANKIND,",
            "counter": "Ayah 3"
        },
        {
            "id": "slide_04_ayah4",
            "duration": 6.5,
            "ar": "مِن شَرِّ ٱلۡوَسۡوَاسِ ٱلۡخَنَّاسِ",
            "en": "FROM THE EVIL OF THE RETREATING WHISPERER,",
            "counter": "Ayah 4"
        },
        {
            "id": "slide_05_ayah5",
            "duration": 6.5,
            "ar": "ٱلَّذِی یُوَسۡوِسُ فِی صُدُورِ ٱلنَّاسِ",
            "en": "WHO WHISPERS INTO THE BREASTS OF MANKIND,",
            "counter": "Ayah 5"
        },
        {
            "id": "slide_06_ayah6",
            "duration": 6.04,
            "ar": "مِنَ ٱلۡجِنَّةِ وَٱلنَّاسِ",
            "en": "FROM AMONG THE JINN AND MANKIND.",
            "counter": "Ayah 6"
        }
    ]

    css = """
      * { margin: 0; padding: 0; box-sizing: border-box; }
      body {
        width: 1920px;
        height: 1080px;
        background-color: #070a06;
        background-image: 
          radial-gradient(circle at 83% 14%, rgba(255, 220, 100, 0.85) 0%, rgba(230, 150, 20, 0.45) 22%, rgba(100, 60, 10, 0.15) 50%, transparent 70%),
          radial-gradient(circle at 50% 50%, #141c13 0%, #0a1009 55%, #030503 100%);
        color: #ffffff;
        font-family: 'Montserrat', sans-serif;
        position: relative;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
      }
      .sun-flare {
        position: absolute;
        top: -50px;
        right: 150px;
        width: 600px;
        height: 600px;
        background: radial-gradient(circle, rgba(255,240,180,0.4) 0%, rgba(255,180,50,0.15) 40%, transparent 75%);
        filter: blur(40px);
        pointer-events: none;
      }
      .vignette {
        position: absolute;
        inset: 0;
        background: radial-gradient(circle at 50% 45%, transparent 45%, rgba(0,0,0,0.7) 85%, rgba(0,0,0,0.92) 100%);
        pointer-events: none;
      }
      .channel-logo-box {
        position: absolute;
        top: 45px;
        left: 65px;
        display: flex;
        flex-direction: column;
        align-items: center;
        filter: drop-shadow(0 4px 10px rgba(0,0,0,0.7));
      }
      .logo-emblem {
        width: 58px;
        height: 52px;
        background: #f5b301;
        border: 2px solid #ffffff;
        border-radius: 6px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'Amiri', serif;
        font-size: 34px;
        font-weight: 700;
        color: #000000;
        line-height: 1;
        box-shadow: inset 0 0 5px rgba(0,0,0,0.3);
      }
      .logo-banner {
        background: #000000;
        color: #ffffff;
        font-size: 9px;
        font-weight: 800;
        letter-spacing: 1.5px;
        padding: 2px 6px;
        border-radius: 2px;
        margin-top: 3px;
        text-transform: uppercase;
        border: 1px solid rgba(255,255,255,0.2);
      }
      .surah-header {
        position: absolute;
        top: 45px;
        right: 75px;
        display: flex;
        flex-direction: column;
        align-items: center;
        filter: drop-shadow(0 3px 12px rgba(0,0,0,0.8));
      }
      .surah-name-ar {
        font-family: 'Amiri', serif;
        font-size: 50px;
        font-weight: 700;
        color: #ffffff;
        direction: rtl;
        line-height: 1.1;
        text-shadow: 0 0 25px rgba(255, 230, 150, 0.6), 0 2px 5px rgba(0,0,0,0.8);
      }
      .surah-name-en {
        font-family: 'Montserrat', sans-serif;
        font-size: 14px;
        font-weight: 700;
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
        margin-top: -30px;
      }
      .arabic-verse {
        font-family: 'Amiri', serif;
        font-size: 68px;
        line-height: 1.8;
        color: #ffffff;
        direction: rtl;
        font-weight: 700;
        text-shadow: 0 4px 22px rgba(0, 0, 0, 0.95), 0 0 20px rgba(255, 255, 255, 0.2);
        margin-bottom: 24px;
      }
      .translation-verse {
        font-size: 26px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 2px;
        line-height: 1.5;
        color: #ffffff;
        text-shadow: 0 3px 12px rgba(0, 0, 0, 0.95);
        max-width: 1200px;
      }
      .ayah-counter {
        position: absolute;
        bottom: 55px;
        font-family: 'Great Vibes', cursive;
        font-size: 46px;
        color: #f7e7c4;
        text-shadow: 0 3px 15px rgba(0,0,0,0.9), 0 0 15px rgba(247, 231, 196, 0.3);
        z-index: 2;
      }
    """

    print("Generating slides using Playwright...")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        
        for sl in slides:
            html = f"""<!DOCTYPE html>
            <html>
            <head>
              <meta charset='UTF-8'>
              <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@600;700;800&family=Great+Vibes&display=swap' rel='stylesheet'>
              <style>{css}</style>
            </head>
            <body>
              <div class='sun-flare'></div>
              <div class='vignette'></div>
              <div class='channel-logo-box'>
                <div class='logo-emblem'>ذكر</div>
                <div class='logo-banner'>ZIKRULLAH TV</div>
              </div>
              <div class='surah-header'>
                <div class='surah-name-ar'>سُورَةُ النَّاسِ</div>
                <div class='surah-name-en'>SURAH AN-NAAS</div>
              </div>
              <div class='recitation-container'>
                <div class='arabic-verse'>{sl['ar']}</div>
                <div class='translation-verse'>{sl['en']}</div>
              </div>
              <div class='ayah-counter'>{sl['counter']}</div>
            </body>
            </html>"""
            page.set_content(html, wait_until="networkidle")
            frame_img = os.path.join(frames_dir, f"{sl['id']}.png")
            page.screenshot(path=frame_img)
            print(f"Generated frame: {frame_img}")
        browser.close()

    # Create concat list
    concat_file = "concat_v2.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for sl in slides:
            path_str = os.path.join(frames_dir, f"{sl['id']}.png").replace("\\", "/")
            f.write(f"file '{path_str}'\nduration {sl['duration']}\n")
        last_path = os.path.join(frames_dir, f"{slides[-1]['id']}.png").replace("\\", "/")
        f.write(f"file '{last_path}'\n")

    ffmpeg_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,
        "-i", audio_path,
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-t", "41.04",
        output_video
    ]
    print("Encoding video with FFmpeg...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(concat_file):
        os.remove(concat_file)
    if res.returncode == 0:
        print(f"Video created successfully at: {output_video}")
    else:
        print("FFmpeg error:", res.stderr)
        sys.exit(1)

if __name__ == "__main__":
    generate_video()
