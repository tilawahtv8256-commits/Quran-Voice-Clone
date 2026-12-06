import numpy as np
from scipy.ndimage import map_coordinates
import time

num_bins = 1025
num_cols = 10000 # ~3.5 minutes of audio
envelope = np.random.rand(num_bins, num_cols)
warp_curve = np.linspace(0.88, 1.0, num_bins)
orig_indices = np.arange(num_bins, dtype=float)
mapped_indices = np.clip(orig_indices * warp_curve, 0, num_bins - 1)

# Method 1: map_coordinates (Vectorized)
t0 = time.time()
r_coords = np.tile(mapped_indices[:, None], (1, num_cols))
c_coords = np.tile(np.arange(num_cols)[None, :], (num_bins, 1))
coords = np.array([r_coords, c_coords])
warped_fast = map_coordinates(envelope, coords, order=1, mode='nearest')
t1 = time.time()
print(f"map_coordinates took: {t1 - t0:.3f} seconds for {num_cols} columns! Shape: {warped_fast.shape}")
