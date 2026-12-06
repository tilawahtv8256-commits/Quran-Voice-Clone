import soundfile as sf
import numpy as np

data, sr = sf.read('data/jobs/job_slot_5_as-sajda/raw_recitation.mp3')
print("Sample rate:", sr, "Shape:", data.shape)

# Let's inspect energy in 0.5s chunks up to 25s
chunk = int(0.5 * sr)
for i in range(50):
    start = i * chunk
    end = (i + 1) * chunk
    rms = np.sqrt(np.mean(data[start:end]**2))
    print(f"Time {i*0.5:.1f}s - {(i+1)*0.5:.1f}s: RMS = {rms:.5f}")
