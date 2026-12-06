import os
import sys
import subprocess
import base64
from playwright.sync_api import sync_playwright

def render_tilawah_video():
    job_dir = "data/jobs/job_4936868aa59a"
    frames_dir = os.path.join(job_dir, "frames_tilawah")
    audio_path = os.path.join(job_dir, "audio.wav")
    output_video = os.path.join(job_dir, "video.mp4")
    os.makedirs(frames_dir, exist_ok=True)

    # Encode user's exact logo image to base64
    logo_path = os.path.join(job_dir, "tilawah_logo.png")
    with open(logo_path, "rb") as f:
        logo_b64 = base64.b64encode(f.read()).decode("utf-8")
    logo_data_uri = f"data:image/png;base64,{logo_b64}"

    slides = [
        {
            "id": "sl_00_bismillah",
            "duration": 6.087,
            "ar": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ",
            "en": "IN THE NAME OF ALLAH, THE ENTIRELY MERCIFUL, THE ESPECIALLY MERCIFUL",
            "counter": "Bismillah"
        },
        {
            "id": "sl_01_ayah1",
            "duration": 6.113,
            "ar": "قُلۡ أَعُوذُ بِرَبِّ ٱلنَّاسِ",
            "en": "SAY, \"I SEEK REFUGE IN THE LORD OF MANKIND,\"",
            "counter": "Ayah 1"
        },
        {
            "id": "sl_02_ayah2",
            "duration": 5.277,
            "ar": "مَلِكِ ٱلنَّاسِ",
            "en": "THE SOVEREIGN OF MANKIND,",
            "counter": "Ayah 2"
        },
        {
            "id": "sl_03_ayah3",
            "duration": 5.355,
            "ar": "إِلَـٰهِ ٱلنَّاسِ",
            "en": "THE GOD OF MANKIND,",
            "counter": "Ayah 3"
        },
        {
            "id": "sl_04_ayah4",
            "duration": 7.993,
            "ar": "مِن شَرِّ ٱلۡوَسۡوَاسِ ٱلۡخَنَّاسِ",
            "en": "FROM THE EVIL OF THE RETREATING WHISPERER,",
            "counter": "Ayah 4"
        },
        {
            "id": "sl_05_ayah5",
            "duration": 7.915,
            "ar": "ٱلَّذِی یُوَسۡوِسُ فِی صُدُورِ ٱلنَّاسِ",
            "en": "WHO WHISPERS INTO THE BREASTS OF MANKIND,",
            "counter": "Ayah 5"
        },
        {
            "id": "sl_06_ayah6",
            "duration": 8.255,
            "ar": "مِنَ ٱلۡجِنَّةِ وَٱلنَّاسِ",
            "en": "FROM AMONG THE JINN AND MANKIND.",
            "counter": "Ayah 6"
        }
    ]

    css = f"""
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      body {{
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
      }}
      .sun-flare {{
        position: absolute;
        top: -50px;
        right: 150px;
        width: 600px;
        height: 600px;
        background: radial-gradient(circle, rgba(255,240,180,0.4) 0%, rgba(255,180,50,0.15) 40%, transparent 75%);
        filter: blur(40px);
        pointer-events: none;
      }}
      .vignette {{
        position: absolute;
        inset: 0;
        background: radial-gradient(circle at 50% 45%, transparent 45%, rgba(0,0,0,0.7) 85%, rgba(0,0,0,0.92) 100%);
        pointer-events: none;
      }}
      
      /* User's Exact Official Tilawah TV Logo (Top Left) */
      .channel-logo {{
        position: absolute;
        top: 45px;
        left: 65px;
        width: 82px;
        height: 91px;
        object-fit: contain;
        border-radius: 8px;
        border: 1.5px solid rgba(255, 255, 255, 0.45);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.9), 0 0 10px rgba(255, 255, 255, 0.15);
      }}

      /* Floating Surah Calligraphy (Top Right) */
      .surah-header {{
        position: absolute;
        top: 45px;
        right: 75px;
        display: flex;
        flex-direction: column;
        align-items: center;
        filter: drop-shadow(0 3px 12px rgba(0,0,0,0.8));
      }}
      .surah-name-ar {{
        font-family: 'Amiri', serif;
        font-size: 52px;
        font-weight: 700;
        color: #ffffff;
        direction: rtl;
        line-height: 1.1;
        text-shadow: 0 0 25px rgba(255, 230, 150, 0.6), 0 2px 5px rgba(0,0,0,0.8);
      }}
      .surah-name-en {{
        font-family: 'Montserrat', sans-serif;
        font-size: 14px;
        font-weight: 700;
        letter-spacing: 4px;
        color: #ffffff;
        text-transform: uppercase;
        margin-top: 2px;
        text-shadow: 0 2px 6px rgba(0,0,0,0.9);
      }}

      /* Center Recitation Area */
      .recitation-container {{
        width: 1550px;
        text-align: center;
        z-index: 2;
        padding: 0 40px;
        display: flex;
        flex-direction: column;
        align-items: center;
        margin-top: -30px;
      }}
      .arabic-verse {{
        font-family: 'Amiri', serif;
        font-size: 70px;
        line-height: 1.8;
        color: #ffffff;
        direction: rtl;
        font-weight: 700;
        text-shadow: 0 4px 22px rgba(0, 0, 0, 0.95), 0 0 20px rgba(255, 255, 255, 0.2);
        margin-bottom: 24px;
      }}
      .translation-verse {{
        font-size: 26px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 2px;
        line-height: 1.5;
        color: #ffffff;
        text-shadow: 0 3px 12px rgba(0, 0, 0, 0.95);
        max-width: 1200px;
      }}

      /* Bottom Cursive Ayah Counter */
      .ayah-counter {{
        position: absolute;
        bottom: 55px;
        font-family: 'Great Vibes', cursive;
        font-size: 48px;
        color: #f7e7c4;
        text-shadow: 0 3px 15px rgba(0,0,0,0.9), 0 0 15px rgba(247, 231, 196, 0.3);
        z-index: 2;
      }}
    """

    print("Rendering 7 slides with user's Tilawah TV logo...")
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
              <img src='{logo_data_uri}' class='channel-logo' alt='Tilawah TV' />
              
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

    # Create concat list with exact durations
    concat_file = "concat_tilawah.txt"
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
        "-t", "46.99",
        output_video
    ]
    print("Encoding video with FFmpeg...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(concat_file):
        os.remove(concat_file)
    if res.returncode == 0:
        print(f"Tilawah TV Video perfectly generated at: {output_video}")
    else:
        print("FFmpeg error:", res.stderr)
        sys.exit(1)

if __name__ == "__main__":
    render_tilawah_video()
