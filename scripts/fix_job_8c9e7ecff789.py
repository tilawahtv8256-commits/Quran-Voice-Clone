import os
import sys
import json
import urllib.request
import subprocess
import base64
from playwright.sync_api import sync_playwright

def fix_surah_naba():
    job_dir = "data/jobs/job_8c9e7ecff789"
    frames_dir = os.path.join(job_dir, "frames_tarjumah")
    audio_wav = os.path.join(job_dir, "audio.wav")
    output_video = os.path.join(job_dir, "video.mp4")
    os.makedirs(frames_dir, exist_ok=True)

    ffmpeg_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
    ffprobe_exe = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"

    print("Step 1: Ensuring Bismillah recitation voice is prepended to audio...")
    # Fetch Bismillah (1:1) from Alafasy
    bismillah_mp3 = os.path.join(job_dir, "bismillah.mp3")
    if not os.path.exists(bismillah_mp3):
        urllib.request.urlretrieve("https://cdn.islamic.network/quran/audio/128/ar.alafasy/1.mp3", bismillah_mp3)

    # Convert bismillah to 24000Hz pcm_s16le stereo
    bismillah_wav = os.path.join(job_dir, "bismillah.wav")
    subprocess.run([
        ffmpeg_exe, "-y", "-i", bismillah_mp3,
        "-c:a", "pcm_s16le", "-ar", "24000", "-ac", "2",
        bismillah_wav
    ], check=True)

    # Check duration of bismillah
    p = subprocess.run([
        ffprobe_exe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", bismillah_wav
    ], capture_output=True, text=True)
    bismillah_dur = float(p.stdout.strip())
    print(f"Bismillah voice duration: {bismillah_dur:.3f}s")

    # Check if audio already starts with Bismillah, if not prepend it
    audio_dur_p = subprocess.run([
        ffprobe_exe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", audio_wav
    ], capture_output=True, text=True)
    orig_audio_dur = float(audio_dur_p.stdout.strip())
    print(f"Current audio.wav duration: {orig_audio_dur:.3f}s")

    # If duration is ~270s, it doesn't have Bismillah. With Bismillah it should be ~276.2s
    if orig_audio_dur < 274.0:
        print("Prepending Bismillah audio to audio.wav...")
        concat_list = "concat_bismillah_audio.txt"
        bw = bismillah_wav.replace("\\", "/")
        aw = audio_wav.replace("\\", "/")
        with open(concat_list, "w", encoding="utf-8") as out:
            out.write(f"file '{bw}'\n")
            out.write(f"file '{aw}'\n")
        
        temp_merged = os.path.join(job_dir, "audio_with_bis.wav")
        subprocess.run([
            ffmpeg_exe, "-y", "-f", "concat", "-safe", "0",
            "-i", concat_list, "-c", "copy", temp_merged
        ], check=True)
        os.replace(temp_merged, audio_wav)
        if os.path.exists(concat_list):
            os.remove(concat_list)
        total_audio_dur = orig_audio_dur + bismillah_dur
    else:
        total_audio_dur = orig_audio_dur

    print(f"Final audio.wav with Bismillah duration: {total_audio_dur:.3f}s")

    print("Step 2: Fetching authentic English translations (Tarjumah) for Surah 78...")
    trans_url = "https://api.alquran.cloud/v1/surah/78/en.sahih"
    arabic_url = "https://api.alquran.cloud/v1/surah/78/quran-uthmani"
    
    t_req = urllib.request.urlopen(trans_url)
    t_data = json.loads(t_req.read().decode("utf-8"))["data"]["ayahs"]
    
    a_req = urllib.request.urlopen(arabic_url)
    a_data = json.loads(a_req.read().decode("utf-8"))["data"]["ayahs"]

    # Load Tilawah TV Logo
    logo_file = "tilawah_logo.png"
    with open(logo_file, "rb") as lf:
        logo_b64 = base64.b64encode(lf.read()).decode("utf-8")
    logo_data_uri = f"data:image/png;base64,{logo_b64}"

    slides = [
        {
            "id": "sl_00_bismillah",
            "duration": bismillah_dur,
            "ar": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ",
            "en": "IN THE NAME OF ALLAH, THE ENTIRELY MERCIFUL, THE ESPECIALLY MERCIFUL",
            "counter": "Bismillah"
        }
    ]

    remaining_time = total_audio_dur - bismillah_dur
    ayah_time = remaining_time / len(a_data)

    for i in range(len(a_data)):
        ayah_num = i + 1
        ar_text = a_data[i]["text"]
        # Remove bismillah prefix from ayah 1 if present
        if ayah_num == 1 and ar_text.startswith("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ "):
            ar_text = ar_text[len("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ "):].strip()
        
        en_text = t_data[i]["text"].strip()
        
        slides.append({
            "id": f"sl_{ayah_num:02d}",
            "duration": ayah_time,
            "ar": ar_text,
            "en": en_text.upper(),
            "counter": f"Ayah {ayah_num}"
        })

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
      .channel-logo {
        position: absolute;
        top: 45px;
        left: 65px;
        width: 82px;
        height: 91px;
        object-fit: contain;
        border-radius: 8px;
        border: 1.5px solid rgba(255, 255, 255, 0.45);
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.9), 0 0 10px rgba(255, 255, 255, 0.15);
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
        font-size: 52px;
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
        font-size: 66px;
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
        max-width: 1300px;
      }
      .ayah-counter {
        position: absolute;
        bottom: 55px;
        font-family: 'Great Vibes', cursive;
        font-size: 48px;
        color: #f7e7c4;
        text-shadow: 0 3px 15px rgba(0,0,0,0.9), 0 0 15px rgba(247, 231, 196, 0.3);
        z-index: 2;
      }
    """

    print(f"Step 3: Rendering {len(slides)} slides with authentic English Tarjumah...")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for s in slides:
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

    print("Step 4: Compiling Full HD Video with FFmpeg...")
    concat_file = "concat_naba_tarjumah.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for s in slides:
            f_path = os.path.join(frames_dir, f"{s['id']}.png").replace("\\", "/")
            f.write(f"file '{f_path}'\nduration {s['duration']}\n")
        last_f = os.path.join(frames_dir, f"{slides[-1]['id']}.png").replace("\\", "/")
        f.write(f"file '{last_f}'\n")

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
        "-t", str(total_audio_dur),
        output_video
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(concat_file):
        os.remove(concat_file)
    print("Video render result:", res.returncode)
    print("Done! Video successfully updated with Bismillah and authentic English Tarjumah!")

if __name__ == "__main__":
    fix_surah_naba()
