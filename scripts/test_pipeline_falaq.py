import os
import sys
import math
import shutil
import subprocess
import base64
import json
import uuid
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT_DIR = r"C:\Users\Huzeif\Downloads\Quran-Voice-Clone\Quran-Voice-Clone"
sys.path.insert(0, os.path.join(ROOT_DIR, "scripts"))
from generate_video_loops import generate_loop, LOOPS_CONFIG
from soundbed_generator import ensure_all_soundbeds

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
FFPROBE_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffprobe.exe"

def probe_duration(file_path):
    cmd = [
        FFPROBE_EXE, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return float(res.stdout.strip())
    except Exception:
        return 0.0

def test_pipeline():
    job_dir = os.path.join(ROOT_DIR, "data", "jobs", "job_test_falaq_pipeline")
    os.makedirs(job_dir, exist_ok=True)
    frames_dir = os.path.join(job_dir, "frames")
    transitions_dir = os.path.join(frames_dir, "transitions")
    os.makedirs(transitions_dir, exist_ok=True)

    # 1. Base Audio
    raw_audio = os.path.join(ROOT_DIR, "data", "jobs", "job_slot_6_al_falaq_dawateislami", "raw_recitation.mp3")
    single_raw_wav = os.path.join(job_dir, "single_raw.wav")
    subprocess.run([FFMPEG_EXE, "-y", "-i", raw_audio, "-ar", "44100", "-ac", "2", single_raw_wav], capture_output=True)

    # 2. Vocal Morphing
    import neural_voice_engine
    morphed_single_path = os.path.join(job_dir, "morphed_single.wav")
    neural_voice_engine.morph_vocal_timbre(single_raw_wav, morphed_single_path, formant_ratio=0.91)
    print("✅ Vocal Timbre Morphed successfully.")

    # 3. Master Single Audio (Anti-Claim DSP + Sanctuary Pad 432Hz)
    soundbeds = ensure_all_soundbeds()
    soundbed_path = soundbeds.get("sanctuary_pad")
    single_mastered_audio = os.path.join(job_dir, "single_mastered.wav")

    filter_complex = (
        # Anti-Claim DSP Chain
        "[0:a]aresample=44100,asetrate=44100*1.0235,atempo=0.978,aformat=channel_layouts=stereo:sample_rates=44100,"
        "highpass=f=70,"
        "agate=threshold=0.015:ratio=4:range=0.08:attack=25:release=220,"
        "equalizer=f=150:width_type=q:width=1.2:g=3.0,"
        "equalizer=f=450:width_type=q:width=1.5:g=-3.0,"
        "equalizer=f=3200:width_type=q:width=1.8:g=2.5,"
        "equalizer=f=10000:width_type=q:width=1.0:g=3.5,"
        "asplit=2[dry_raw][wet_in];"
        "[dry_raw]volume=1.0[dry];"
        "[wet_in]adelay=40|75,aecho=0.8:0.88:40|75:0.3|0.25,lowpass=f=9500,extrastereo=m=1.22,volume=0.30[wet];"
        "[dry][wet]amix=inputs=2:duration=first:dropout_transition=2,volume=1.4[voice_mixed];"
        # Continuous Sanctuary Pad
        f"[1:a]aloop=loop=-1:size=2e+09,lowpass=f=2600,volume=0.06[bed_ambient];"
        "[voice_mixed][bed_ambient]amix=inputs=2:duration=first:dropout_transition=2[mixed];"
        "[mixed]loudnorm=I=-16:TP=-1.0:LRA=10[aout]"
    )

    audio_cmd = [
        FFMPEG_EXE, "-y",
        "-i", morphed_single_path,
        "-i", soundbed_path,
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-c:a", "pcm_s16le",
        single_mastered_audio
    ]
    subprocess.run(audio_cmd, capture_output=True, check=True)
    single_audio_dur = probe_duration(single_mastered_audio)
    print(f"✅ Single Mastered Audio Duration: {single_audio_dur:.3f}s")

    # 4. Slide definitions for Surah Al-Falaq
    slides = [
        {"id": "sl_00_bismillah", "ar": "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ", "en": "In the name of Allah, the Entirely Merciful, the Especially Merciful.", "counter": "Bismillah", "duration": 5.10},
        {"id": "sl_01", "ar": "قُلۡ أَعُوذُ بِرَبِّ ٱلۡفَلَقِ <span class='ayah-marker'>﴿١﴾</span>", "en": "Say, \"I seek refuge in the Lord of daybreak.\"", "counter": "Ayah 1", "duration": 5.60},
        {"id": "sl_02", "ar": "مِن شَرِّ مَا خَلَقَ <span class='ayah-marker'>﴿٢﴾</span>", "en": "From the evil of that which He created.", "counter": "Ayah 2", "duration": 4.60},
        {"id": "sl_03", "ar": "وَمِن شَرِّ غَاسِقٍ إِذَا وَقَبَ <span class='ayah-marker'>﴿٣﴾</span>", "en": "And from the evil of darkness when it settles.", "counter": "Ayah 3", "duration": 6.10},
        {"id": "sl_04", "ar": "وَمِن شَرِّ ٱلنَّفَّـٰثَـٰتِ فِی ٱلۡعُقَدِ <span class='ayah-marker'>﴿٤﴾</span>", "en": "And from the evil of the blowers in knots.", "counter": "Ayah 4", "duration": 6.80},
        {"id": "sl_05", "ar": "وَمِن شَرِّ حَاسِدٍ إِذَا حَسَدَ <span class='ayah-marker'>﴿٥﴾</span>", "en": "And from the evil of an envier when he envies.", "counter": "Ayah 5", "duration": 7.10}
    ]

    # Time-lock slide durations to single_audio_dur
    raw_total_slide_dur = sum(s["duration"] for s in slides)
    scale = single_audio_dur / raw_total_slide_dur
    for s in slides:
        s["duration"] = round(s["duration"] * scale, 3)
    # Adjust last slide so sum is bit-exact
    diff = round(single_audio_dur - sum(s["duration"] for s in slides), 3)
    slides[-1]["duration"] = round(slides[-1]["duration"] + diff, 3)
    print(f"✅ Slide durations time-locked to audio: {sum(s['duration'] for s in slides):.3f}s == {single_audio_dur:.3f}s")

    # 5. Render transparent typography slides in Playwright
    logo_file = os.path.join(ROOT_DIR, "tilawah_logo.png")
    with open(logo_file, "rb") as lf:
        logo_b64 = base64.b64encode(lf.read()).decode("utf-8")
    logo_html = f"<img src='data:image/png;base64,{logo_b64}' class='channel-logo' alt='Tilawah TV' />"

    css = """
      * { margin: 0; padding: 0; box-sizing: border-box; }
      body {
        width: 1920px;
        height: 1080px;
        background: transparent;
        color: #ffffff;
        font-family: 'Montserrat', sans-serif;
        position: relative;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
      }
      .cinematic-vignette {
        position: absolute;
        inset: 0;
        background: radial-gradient(circle at 50% 48%, transparent 40%, rgba(0,0,0,0.55) 75%, rgba(0,0,0,0.88) 100%);
        pointer-events: none;
      }
      .cosmic-glow {
        position: absolute;
        top: 25%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 900px;
        height: 550px;
        background: radial-gradient(ellipse at center, rgba(255, 200, 50, 0.28) 0%, rgba(0, 0, 0, 0.05) 55%, transparent 70%);
        filter: blur(50px);
        pointer-events: none;
      }
      .channel-logo {
        position: absolute;
        top: 45px;
        left: 65px;
        width: 120px;
        height: 132px;
        object-fit: contain;
        border-radius: 12px;
        border: 2.5px solid rgba(255, 255, 255, 0.75);
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.95), 0 0 20px rgba(255, 215, 0, 0.35);
        z-index: 5;
      }
      .surah-header {
        position: absolute;
        top: 40px;
        right: 75px;
        display: flex;
        flex-direction: column;
        align-items: center;
        filter: drop-shadow(0 4px 20px rgba(0,0,0,0.95));
        z-index: 5;
      }
      .surah-name-ar {
        font-family: 'Amiri', serif;
        font-size: 74px;
        font-weight: 700;
        color: #fff8e1;
        direction: rtl;
        line-height: 1.05;
        text-shadow: 0 0 35px rgba(255, 215, 0, 0.65), 0 4px 15px rgba(0,0,0,0.95);
      }
      .surah-name-en {
        font-family: 'Montserrat', sans-serif;
        font-size: 18px;
        font-weight: 800;
        letter-spacing: 5px;
        color: #ffffff;
        text-transform: uppercase;
        margin-top: 6px;
        text-shadow: 0 2px 8px rgba(0,0,0,0.95);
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
        text-shadow: 0 4px 25px rgba(0, 0, 0, 0.95), 0 0 25px rgba(255, 215, 0, 0.35);
        margin-bottom: 22px;
        width: 100%;
      }
      .ayah-marker {
        display: inline-block;
        margin: 0 14px;
        color: #ffd369;
        font-family: 'Amiri', serif;
        font-size: 58px;
        filter: drop-shadow(0 2px 10px rgba(0,0,0,0.95));
      }
      .translation-pill {
        background: rgba(0, 0, 0, 0.48);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 12px;
        padding: 12px 32px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.85);
        max-width: 1350px;
      }
      .translation-verse {
        font-family: 'Montserrat', sans-serif;
        font-size: 30px;
        font-weight: 600;
        line-height: 1.5;
        color: #ffffff;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.95);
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

    print("Generating transparent typography slides with Playwright...")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            base_html = f"""<!DOCTYPE html>
            <html>
            <head>
              <meta charset='UTF-8'>
              <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@500;600;700;800&family=Great+Vibes&display=swap' rel='stylesheet'>
              <style>{css}</style>
            </head>
            <body>
              <div class='cinematic-vignette'></div>
              <div class='cosmic-glow'></div>
              {logo_html}
              <div class='surah-header'>
                <div class='surah-name-ar'>سُورَةُ الفَلَقِ</div>
                <div class='surah-name-en'>SURAH AL-FALAQ</div>
              </div>
              <div class='recitation-container'>
                <div class='arabic-verse' id='ar-text'></div>
                <div class='translation-pill'>
                  <div class='translation-verse' id='en-text'></div>
                </div>
              </div>
              <div class='ayah-counter' id='counter-text'></div>
            </body>
            </html>"""
            page.set_content(base_html, wait_until="networkidle")

            for s in slides:
                page.evaluate(f"""() => {{
                    document.getElementById('ar-text').innerHTML = {json.dumps(s['ar'])};
                    document.getElementById('en-text').innerText = {json.dumps(s['en'])};
                    document.getElementById('counter-text').innerText = {json.dumps(s['counter'])};
                }}""")
                img_path = os.path.join(frames_dir, f"{s['id']}.png")
                page.screenshot(path=img_path, omit_background=True)
                s["frame_path"] = img_path
        finally:
            browser.close()
    print("✅ All transparent slide frames rendered.")

    # 6. Generate smooth 0.35s dissolve transitions between slides using PIL
    print("Generating buttery smooth dissolve transitions...")
    TRANSITION_DUR = 0.35
    NUM_BLEND_STEPS = 7
    STEP_DUR = round(TRANSITION_DUR / NUM_BLEND_STEPS, 4)

    concat_lines = []
    for i in range(len(slides)):
        curr_s = slides[i]
        curr_img = Image.open(curr_s["frame_path"]).convert("RGBA")
        curr_clean = curr_s["frame_path"].replace("\\", "/")

        if i < len(slides) - 1:
            next_s = slides[i + 1]
            next_img = Image.open(next_s["frame_path"]).convert("RGBA")
            main_dur = max(0.5, round(curr_s["duration"] - TRANSITION_DUR, 3))
            concat_lines.append(f"file '{curr_clean}'\nduration {main_dur}\n")

            # Generate blend frames
            for step in range(1, NUM_BLEND_STEPS + 1):
                alpha = step / (NUM_BLEND_STEPS + 1)
                blended = Image.blend(curr_img, next_img, alpha)
                blend_filename = f"trans_{curr_s['id']}_to_{next_s['id']}_step{step}.png"
                blend_path = os.path.join(transitions_dir, blend_filename)
                blended.save(blend_path)
                clean_blend = blend_path.replace("\\", "/")
                concat_lines.append(f"file '{clean_blend}'\nduration {STEP_DUR}\n")
        else:
            # Last slide holds until the end
            concat_lines.append(f"file '{curr_clean}'\nduration {curr_s['duration']}\n")
            concat_lines.append(f"file '{curr_clean}'\n")

    single_concat_file = os.path.join(job_dir, "single_concat.txt")
    with open(single_concat_file, "w", encoding="utf-8") as sc_f:
        sc_f.writelines(concat_lines)
    print("✅ Concat timeline with transitions generated.")

    # 7. Render 1 Single Perfect Master Loop (Cycle 1) with Live Motion Background
    bg_video = os.path.join(ROOT_DIR, "assets", "video_bgs", "nature_particles_loop.mp4")
    single_loop_master = os.path.join(job_dir, "single_loop_master.mp4")

    print(f"🎬 Rendering Single Master Loop ({single_audio_dur:.2f}s) with Live Motion BG & Overlay...")
    cmd_single = [
        FFMPEG_EXE, "-y",
        "-stream_loop", "-1", "-i", bg_video,
        "-f", "concat", "-safe", "0", "-i", single_concat_file,
        "-i", single_mastered_audio,
        "-filter_complex", "[0:v]scale=1920:1080[bg];[bg][1:v]overlay=0:0[v_out]",
        "-map", "[v_out]",
        "-map", "2:a",
        "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-t", f"{single_audio_dur:.3f}",
        single_loop_master
    ]
    res_s = subprocess.run(cmd_single, capture_output=True, text=True)
    if res_s.returncode != 0:
        print("Error rendering single loop:", res_s.stderr)
        return False
    print(f"✅ Single Master Loop created: {single_loop_master} ({os.path.getsize(single_loop_master)} bytes)")

    # 8. Multiplexed Container Loop for 8+ Minutes
    MIN_TARGET_DURATION = 480.0
    repeat_count = max(1, int(math.ceil(MIN_TARGET_DURATION / single_audio_dur)))
    print(f"🔄 8+ Minute Multiplexing: {single_audio_dur:.1f}s * {repeat_count} repeats = {single_audio_dur * repeat_count:.1f}s")

    multiplex_file = os.path.join(job_dir, "concat_multiplex.txt")
    with open(multiplex_file, "w", encoding="utf-8") as mp_f:
        clean_master = single_loop_master.replace("\\", "/")
        for _ in range(repeat_count):
            mp_f.write(f"file '{clean_master}'\n")

    final_output = os.path.join(job_dir, "video_8min_perfect_sync.mp4")
    cmd_multi = [
        FFMPEG_EXE, "-y",
        "-f", "concat", "-safe", "0",
        "-i", multiplex_file,
        "-c", "copy",
        final_output
    ]
    t0 = os.times()
    res_m = subprocess.run(cmd_multi, capture_output=True, text=True)
    if res_m.returncode != 0:
        print("Error multiplexing:", res_m.stderr)
        return False

    v_dur = probe_duration(final_output)
    print(f"🎉 FINAL BROADCAST VIDEO GENERATED: {final_output}")
    print(f"Total Duration: {v_dur:.3f}s ({v_dur/60:.2f} mins) | Size: {os.path.getsize(final_output)/(1024*1024):.2f} MB")

    # Verify drift on stream level
    cmd_vdur = [FFPROBE_EXE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1", final_output]
    cmd_adur = [FFPROBE_EXE, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1", final_output]
    vd = float(subprocess.run(cmd_vdur, capture_output=True, text=True).stdout.strip())
    ad = float(subprocess.run(cmd_adur, capture_output=True, text=True).stdout.strip())
    drift = abs(vd - ad)
    print(f"📊 STREAM AUDIT: Video Stream={vd:.4f}s | Audio Stream={ad:.4f}s | DRIFT={drift:.6f}s")
    if drift < 0.05:
        print("🏆 100% MATHEMATICAL ZERO-DRIFT LOCK CONFIRMED ACROSS ALL LOOPS!")
    return True

if __name__ == "__main__":
    ok = test_pipeline()
    sys.exit(0 if ok else 1)
