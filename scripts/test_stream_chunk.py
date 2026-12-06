import numpy as np
import scipy.signal as signal
from scipy.ndimage import gaussian_filter1d, map_coordinates
import time

def transform_chunk(chunk_data, sr, formant_ratio=0.88):
    nperseg = 2048
    noverlap = 1536
    f, t, Zxx = signal.stft(chunk_data, fs=sr, window='hann', nperseg=nperseg, noverlap=noverlap)
    mag = np.abs(Zxx)
    phase = np.angle(Zxx)
    envelope = gaussian_filter1d(mag, sigma=7.0, axis=0)
    harmonics = mag / (envelope + 1e-8)
    
    num_bins = len(f)
    freqs = f
    warp_curve = np.ones_like(freqs)
    f_low, f_high = 3000.0, 5000.0
    for i, freq in enumerate(freqs):
        if freq <= f_low: warp_curve[i] = formant_ratio
        elif freq >= f_high: warp_curve[i] = 1.0
        else:
            w = 0.5 * (1.0 + np.cos(np.pi * (freq - f_low) / (f_high - f_low)))
            warp_curve[i] = w * formant_ratio + (1.0 - w) * 1.0

    orig_indices = np.arange(num_bins, dtype=float)
    mapped_indices = np.clip(orig_indices * warp_curve, 0, num_bins - 1)
    
    r_coords = np.tile(mapped_indices[:, None], (1, envelope.shape[1]))
    c_coords = np.tile(np.arange(envelope.shape[1])[None, :], (num_bins, 1))
    coords = np.array([r_coords, c_coords])
    warped_envelope = np.maximum(map_coordinates(envelope, coords, order=1, mode='nearest'), 1e-8)
    
    new_mag = warped_envelope * harmonics
    new_Zxx = new_mag * np.exp(1j * phase)
    _, reconstructed = signal.istft(new_Zxx, fs=sr, window='hann', nperseg=nperseg, noverlap=noverlap)
    return reconstructed[:len(chunk_data)]

# Test streaming over 3 minutes of synthetic audio
sr = 24000
total_len = 3 * 60 * sr
dummy_audio = np.random.randn(total_len) * 0.1

t0 = time.time()
chunk_size = 60 * sr
hop = chunk_size
output_chunks = []
for start in range(0, total_len, hop):
    end = min(start + chunk_size, total_len)
    ch = dummy_audio[start:end]
    res_ch = transform_chunk(ch, sr, formant_ratio=0.88)
    output_chunks.append(res_ch)

final = np.concatenate(output_chunks)
t1 = time.time()
print(f"Streaming chunked transform completed in: {t1 - t0:.2f} seconds! Output shape: {final.shape}")
