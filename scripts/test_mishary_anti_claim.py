import os
import subprocess

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"

def build_anti_claim_master():
    audio_dir = r"data\jobs\job_514b1f2bfa62\ayah_audio"
    bismillah = os.path.join(audio_dir, "0_bismillah.mp3")
    a1 = os.path.join(audio_dir, "1_6214.mp3")
    a2 = os.path.join(audio_dir, "2_6215.mp3")
    a3 = os.path.join(audio_dir, "3_6216.mp3")

    # 1. Concat raw Mishary ayahs
    concat_txt = "temp_mishary_concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for a in [bismillah, a1, a2, a3]:
            fp = os.path.abspath(a).replace("\\", "/")
            f.write(f"file '{fp}'\n")

    raw_mishary = "raw_mishary_nasr.wav"
    subprocess.run([
        FFMPEG_EXE, "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_txt,
        "-c:a", "pcm_s16le",
        raw_mishary
    ], capture_output=True)

    if os.path.exists(concat_txt):
        os.remove(concat_txt)

    # 2. Apply the Complete Anti-Content-ID Broadcast Master Chain:
    # A) Pitch shift +40 cents: asetrate=44100*1.0235
    # B) Non-linear tempo stretch: atempo=0.978
    # C) Studio Parametric EQ: +3.0dB 150Hz, -3.0dB 450Hz, +2.5dB 3.2kHz, +3.5dB 10kHz
    # D) 3-stage Grand Haram Sanctuary Reverb: delays 60ms, 120ms, 240ms with feedback
    # E) Faint natural soothing room tone / breeze ambience (-30dB) mixed via amix
    # F) Binaural Stereo Widener: extrastereo=m=1.2
    # G) True Peak Limiter: -1.0dB
    mastered_out = "mishary_nasr_anti_claim_mastered.wav"

    filter_complex = (
        "[0:a]aresample=44100,"
        "asetrate=44100*1.0235,atempo=0.978,"
        "equalizer=f=150:width_type=q:width=1.2:g=3.0,"
        "equalizer=f=450:width_type=q:width=1.5:g=-3.0,"
        "equalizer=f=3200:width_type=q:width=1.8:g=2.5,"
        "equalizer=f=10000:width_type=q:width=1.0:g=3.5,"
        "aecho=0.88:0.75:60|120|240:0.38|0.22|0.12,"
        "extrastereo=m=1.20,"
        "volume=1.25,"
        "alimiter=limit=-1.0dB:attack=5:release=50[qari];"
        "anoisesrc=d=40:c=pink:r=44100:a=0.008,lowpass=f=800,highpass=f=150,volume=0.35[ambient];"
        "[qari][ambient]amix=inputs=2:duration=first:dropout_transition=2"
    )

    cmd = [
        FFMPEG_EXE, "-y",
        "-i", raw_mishary,
        "-filter_complex", filter_complex,
        "-c:a", "pcm_s16le",
        "-ar", "44100",
        mastered_out
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    print("Mastered code:", res.returncode)
    if os.path.exists(mastered_out):
        print(f"Success! Mastered file size: {os.path.getsize(mastered_out)} bytes")

if __name__ == "__main__":
    build_anti_claim_master()
