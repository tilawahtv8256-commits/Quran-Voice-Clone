import soundfile as sf
import numpy as np

raw_data, raw_sr = sf.read("data/jobs/job_slot_5_as-sajda/raw_recitation.mp3")
print("Raw sample rate:", raw_sr, "channels:", raw_data.shape)

# Let's check pause noise in raw_recitation.mp3 between 12.0s and 12.7s
pause_chunk = raw_data[int(12.0 * raw_sr):int(12.6 * raw_sr)]
rms_pause = np.sqrt(np.mean(pause_chunk**2))
peak_pause = np.max(np.abs(pause_chunk))
print(f"Raw file pause noise: RMS={20*np.log10(rms_pause):.2f} dB, Peak={20*np.log10(peak_pause):.2f} dB")

# Check spectrum of the pause to see if there is tape hiss / mic room hum
fft_p = np.abs(np.fft.rfft(pause_chunk))
freqs_p = np.fft.rfftfreq(len(pause_chunk), 1.0/raw_sr)
print("Top 5 noise frequencies in pause:", freqs_p[np.argsort(fft_p)[-5:]])
