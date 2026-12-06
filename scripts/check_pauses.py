import soundfile as sf
import numpy as np

# Let's inspect the silence / background noise between verses in Abdul Rahman Mossad vs Ours
data_mossad, sr_m = sf.read("data/reference_voices/bl_hook.wav")
data_ours, sr_o = sf.read("data/jobs/job_slot_5_as-sajda/pure_surah_sajda_unclaimed.wav")
data_master, sr_mst = sf.read("quran_voice_sample_zikrullah_grade.mp3")

if len(data_mossad.shape) > 1: data_mossad = np.mean(data_mossad, axis=1)
if len(data_ours.shape) > 1: data_ours = np.mean(data_ours, axis=1)
if len(data_master.shape) > 1: data_master = np.mean(data_master, axis=1)

print("Mossad length:", len(data_mossad)/sr_m)
print("Ours length:", len(data_ours)/sr_o)
print("Master length:", len(data_master)/sr_mst)

# Check energy in silent pauses (e.g. min energy 0.5s window)
def min_pause_energy(arr, sr):
    win = int(0.5 * sr)
    min_rms = 999
    for i in range(0, len(arr)-win, int(0.2*sr)):
        rms = np.sqrt(np.mean(arr[i:i+win]**2))
        if rms < min_rms: min_rms = rms
    return min_rms

print("Mossad pause noise floor RMS:", min_pause_energy(data_mossad, sr_m))
print("VoiceStudio base pause noise floor RMS:", min_pause_energy(data_ours, sr_o))
print("Master sample (with soundbed) pause noise floor RMS:", min_pause_energy(data_master, sr_mst))
