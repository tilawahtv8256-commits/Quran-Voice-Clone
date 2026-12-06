import subprocess
import os
import json
import numpy as np
import soundfile as sf

FFMPEG_EXE = r"C:\Users\Huzeif\Downloads\FTX Comm\ControlCenter\bin\ffmpeg.exe"
in_wav = "data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav"
soundbed = "assets/audio/sanctuary_pad_432hz.wav"
out_test = "data/jobs/job_slot_5_as-sajda/test_mossad_grade_master.wav"

# 4 Fixes in Filter Complex:
# 1. Chest Warmth: equalizer=f=180:width_type=o:width=1.2:g=5.5
# 2. De-essing / Soft sheen: equalizer=f=3500:width_type=o:width=1.5:g=-4.0, lowpass=f=11000 on wet reverb
# 3. Stereo Spatializer: adelay=35|65, extrastereo=m=1.35 on wet reverb
# 4. Loudness: loudnorm=I=-16:TP=-1.0:LRA=10

filter_complex = (
    # Step 1: Vocal Pre-EQ (Chest warmth + De-ess)
    "[0:a]aresample=44100,aformat=channel_layouts=stereo:sample_rates=44100,"
    "equalizer=f=180:width_type=o:width=1.2:g=5.5,"
    "equalizer=f=450:width_type=o:width=1.2:g=-3.0,"
    "equalizer=f=3500:width_type=o:width=1.5:g=-4.0,"
    "asplit=2[dry_raw][wet_in];"
    
    # Dry Vocal (Crisp & centered)
    "[dry_raw]volume=1.0[dry];"
    
    # Wet Reverb (Binaural 3D Haas Reverb: 35ms left, 65ms right + Cathedral Echo + Lowpass)
    "[wet_in]adelay=35|65,"
    "aecho=0.85:0.70:80|160|320:0.35|0.20|0.10,"
    "lowpass=f=10500,"
    "extrastereo=m=1.35,"
    "volume=0.32[wet];"
    
    # Mix Dry + 3D Wet
    "[dry][wet]amix=inputs=2:duration=first:dropout_transition=2,volume=1.6[qari];"
    
    # Soundbed Pad (subtle 432Hz ambient bed)
    "[1:a]aformat=channel_layouts=stereo:sample_rates=44100,volume=0.22,lowpass=f=2500[bed];"
    
    # Mix Qari + Bed
    "[qari][bed]amix=inputs=2:duration=first:dropout_transition=2,volume=1.5[mixed];"
    
    # Final Mastering: YouTube EBU R128 Broadcast Loudnorm (-16 LUFS, True Peak -1.0 dBFS)
    "[mixed]loudnorm=I=-16:TP=-1.0:LRA=10[aout]"
)

cmd = [
    FFMPEG_EXE, "-y",
    "-t", "30", "-i", in_wav,
    "-stream_loop", "2", "-i", soundbed,
    "-filter_complex", filter_complex,
    "-map", "[aout]",
    out_test
]

print("Executing test mastering chain...")
subprocess.run(cmd, check=True)

# Analyze output
data, sr = sf.read(out_test)
stereo_corr = np.corrcoef(data[:, 0], data[:, 1])[0, 1]
mono = np.mean(data, axis=1)

fft_vals = np.abs(np.fft.rfft(mono))
fft_freqs = np.fft.rfftfreq(len(mono), 1.0 / sr)
total_energy = np.sum(fft_vals**2) + 1e-12

chest_warmth = np.sum(fft_vals[(fft_freqs >= 100) & (fft_freqs < 350)]**2) / total_energy
presence = np.sum(fft_vals[(fft_freqs >= 1500) & (fft_freqs < 5000)]**2) / total_energy

rms = np.sqrt(np.mean(mono**2))
peak = np.max(np.abs(mono))

print(f"RESULTS FOR NEW AUDIO MASTER:")
print(f"  RMS Loudness: {20 * np.log10(rms):.2f} dB (Previous was -26.0 dB)")
print(f"  Peak Level: {20 * np.log10(peak):.2f} dB (Previous was -12.7 dB)")
print(f"  Stereo Width Index: {1.0 - stereo_corr:.3f} (Previous was 0.000 Mono)")
print(f"  Chest Warmth (100-350Hz): {chest_warmth * 100:.2f}% (Previous was 49.0%)")
print(f"  Presence (1.5-5kHz): {presence * 100:.2f}% (Previous was 14.4%)")
