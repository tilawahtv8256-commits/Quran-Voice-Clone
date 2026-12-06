import subprocess
import os

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
in_wav = "data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav"
out_clean_mp3 = "quran_voice_pure_acapella_reverb.mp3"

# Pure Acapella Mastering (NO SYNTH SOUNDBED AT ALL! Pure human voice + sacred mosque acoustics)
filter_complex = (
    # 1. Chest Warmth (180Hz) + De-ess (3500Hz)
    "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
    "equalizer=f=180:width_type=o:width=1.2:g=5.0,"
    "equalizer=f=450:width_type=o:width=1.2:g=-3.0,"
    "equalizer=f=3500:width_type=o:width=1.5:g=-4.0,"
    "asplit=2[dry_raw][wet_in];"
    
    # 2. Dry Vocal (Direct Center)
    "[dry_raw]volume=1.0[dry];"
    
    # 3. 3D Binaural Mosque Reverb (Clean Haas + Natural Decay, NO DRONE)
    "[wet_in]adelay=35|65,"
    "aecho=0.85:0.65:80|160|320:0.32|0.18|0.08,"
    "lowpass=f=10000,"
    "extrastereo=m=1.30,"
    "volume=0.28[wet];"
    
    # 4. Mix Dry + Wet
    "[dry][wet]amix=inputs=2:duration=first:dropout_transition=2,volume=1.6[mixed];"
    
    # 5. EBU R128 Loudness Target (-16.0 LUFS)
    "[mixed]loudnorm=I=-16:TP=-1.0:LRA=10[aout]"
)

cmd = [
    FFMPEG_EXE, "-y",
    "-t", "90",
    "-i", in_wav,
    "-filter_complex", filter_complex,
    "-map", "[aout]",
    "-c:a", "libmp3lame",
    "-b:a", "320k",
    out_clean_mp3
]

print("Rendering Pure Acapella Master (NO drone/soundbed)...")
subprocess.run(cmd, check=True)
print(f"Generated: {os.path.abspath(out_clean_mp3)} ({os.path.getsize(out_clean_mp3)} bytes)")
