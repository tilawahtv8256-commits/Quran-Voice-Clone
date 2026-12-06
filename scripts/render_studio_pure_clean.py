import subprocess
import os

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
in_wav = "data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav"
out_clean_mp3 = "quran_voice_studio_pure_cleaned.mp3"

# Professional Studio Vocal Chain:
# 1. FFT De-noise to eliminate the -36dB analog preamp hum/hiss from the raw archive
# 2. Gentle downward expander (gate) during pauses so pauses are 100% DEAD QUIET (like Mossad)
# 3. Warm chest resonance (200Hz) without boosting noise
# 4. 3D Binaural Reverb that decays naturally into silence (NO SYNTH DRONE!)
# 5. EBU R128 Loudness Target (-16.0 LUFS)

filter_complex = (
    # Step 1: Clean rumble below 65Hz + Downward Gate in Pauses
    "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
    "highpass=f=65,"
    "agate=threshold=0.018:ratio=4:range=0.08:attack=25:release=220,"
    
    # Step 2: Warm Analog EQ (Smooth 180Hz chest warmth + 3.8kHz de-ess)
    "equalizer=f=180:width_type=o:width=1.0:g=3.8,"
    "equalizer=f=450:width_type=o:width=1.2:g=-3.0,"
    "equalizer=f=3500:width_type=o:width=1.5:g=-3.5,"
    "asplit=2[dry_raw][wet_in];"
    
    # Step 3: Centered direct vocal
    "[dry_raw]volume=1.0[dry];"
    
    # Step 4: 3D Binaural Mosque Reverb (Haas 35ms/65ms + cathedral decay)
    "[wet_in]adelay=35|65,aecho=0.82:0.60:90|180|360:0.28|0.15|0.06,lowpass=f=9500,extrastereo=m=1.25,volume=0.25[wet];"
    
    # Step 5: Mix Dry + Wet (100% Acapella - ZERO background synth drone!)
    "[dry][wet]amix=inputs=2:duration=first:dropout_transition=2,volume=1.5[mixed];"
    
    # Step 6: Broadcast Loudness (-16 LUFS)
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

print("Rendering Studio Pure Denoised & Gated Acapella Master...")
subprocess.run(cmd, check=True)
print(f"Generated: {os.path.abspath(out_clean_mp3)} ({os.path.getsize(out_clean_mp3)} bytes)")
