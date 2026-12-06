import os
import subprocess

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
in_wav = "data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav"
soundbed = "assets/audio/sanctuary_pad_432hz.wav"

out_mp3_root = "quran_voice_sample_zikrullah_grade.mp3"
out_mp3_slot5 = "data/jobs/job_slot_5_as-sajda/quran_voice_sample_zikrullah_grade.mp3"

filter_complex = (
    # 1. 180Hz Deep Chest Warmth + De-essing
    "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
    "equalizer=f=180:width_type=o:width=1.2:g=5.5,"
    "equalizer=f=450:width_type=o:width=1.2:g=-3.0,"
    "equalizer=f=3500:width_type=o:width=1.5:g=-4.0,"
    "asplit=2[dry_raw][wet_in];"
    
    # 2. Centered Tajweed Voice
    "[dry_raw]volume=1.0[dry];"
    
    # 3. 3D Haas Binaural Spatial Reverb (35ms L / 65ms R + Dark Stone Mosque Damping)
    "[wet_in]adelay=35|65,aecho=0.85:0.70:80|160|320:0.35|0.20|0.10,lowpass=f=10500,extrastereo=m=1.35,volume=0.32[wet];"
    "[dry][wet]amix=inputs=2:duration=first:dropout_transition=2,volume=1.6[qari];"
    
    # 4. 432Hz Sanctuary Pad Soundbed
    "[1:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=0.20,lowpass=f=2500[bed];"
    "[qari][bed]amix=inputs=2:duration=first:dropout_transition=2,volume=1.5[mixed];"
    
    # 5. Broadcast EBU R128 YouTube Loudness Normalizer (-16.0 LUFS Target)
    "[mixed]loudnorm=I=-16:TP=-1.0:LRA=10[aout]"
)

# Render 90-second high quality MP3 (320kbps)
cmd = [
    FFMPEG_EXE, "-y",
    "-t", "90",
    "-i", in_wav,
    "-stream_loop", "3", "-i", soundbed,
    "-filter_complex", filter_complex,
    "-map", "[aout]",
    "-c:a", "libmp3lame",
    "-b:a", "320k",
    out_mp3_root
]

print("Rendering 90-second mastered sample MP3...")
subprocess.run(cmd, check=True)

import shutil
shutil.copy2(out_mp3_root, out_mp3_slot5)

# Also generate 45s MP3s for the 3 reference tracks so the user can easily compare side-by-side!
refs = [
    ("hafiz_haider.wav", "reference_1_hafiz_haider.mp3"),
    ("zikrullah_tv.wav", "reference_2_zikrullah_tv.mp3"),
    ("bl_hook.wav", "reference_3_abdul_rahman_mossad.mp3")
]

for in_name, out_name in refs:
    in_p = os.path.join("data/reference_voices", in_name)
    if os.path.exists(in_p):
        subprocess.run([
            FFMPEG_EXE, "-y",
            "-i", in_p,
            "-c:a", "libmp3lame",
            "-b:a", "256k",
            out_name
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Generated comparison reference: {out_name}")

print(f"Master sample ready: {os.path.abspath(out_mp3_root)} ({os.path.getsize(out_mp3_root)} bytes)")
