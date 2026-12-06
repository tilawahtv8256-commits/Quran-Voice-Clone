import os
import math
import wave
import numpy as np
import scipy.signal as sig

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(ROOT_DIR, "assets", "audio")


def _write_stereo_wav(path, audio_2ch, sr=44100):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clipped = np.clip(audio_2ch, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


def generate_masjid_impulse_response(path, duration=2.0, sr=44100):
    """
    Studio-grade Binaural Masjid Al-Haram Convolution Reverb Impulse Response.
    Smooth exponential decay + diffused early reflections + warm high-end air damping
    (eliminates robotic metallic aecho slapback).
    """
    n = int(sr * duration)
    rng = np.random.default_rng(42)
    t = np.arange(n) / sr
    env = np.exp(-t / 0.60) * (1.0 - np.exp(-t / 0.015))
    ir_l = rng.standard_normal(n) * env
    ir_r = rng.standard_normal(n) * env

    for delay_ms, amp in [(22, 0.22), (36, 0.18), (54, 0.14), (78, 0.10), (110, 0.07)]:
        idx = int(delay_ms * sr / 1000)
        if idx + int(0.004 * sr) < n:
            ir_l[idx] += amp
            ir_r[idx + int(0.004 * sr)] += amp * 0.92

    b_lp, a_lp = sig.butter(2, 3400 / (sr / 2), btype="low")
    b_hp, a_hp = sig.butter(2, 165 / (sr / 2), btype="high")
    ir = np.stack([
        sig.lfilter(b_hp, a_hp, sig.lfilter(b_lp, a_lp, ir_l)),
        sig.lfilter(b_hp, a_hp, sig.lfilter(b_lp, a_lp, ir_r)),
    ], axis=1)
    ir = ir / (np.sqrt(np.sum(ir ** 2) / 2.0) + 1e-12) * 0.42
    return _write_stereo_wav(path, ir, sr=sr)


def generate_sanctuary_pad(path, duration=35, sr=44100):
    """
    Warm, natural Sanctuary Room & Soft Wind Ambience (NO 108Hz sine-wave drone hum).
    Keeps pauses peaceful and alive at ~-27 dB without muddying low-end clarity.
    """
    n = sr * duration
    rng = np.random.default_rng(101)
    w = rng.standard_normal((n, 2))
    b_lp, a_lp = sig.butter(2, 1600 / (sr / 2), btype="low")
    b_hp, a_hp = sig.butter(2, 220 / (sr / 2), btype="high")
    bed = sig.lfilter(b_hp, a_hp, sig.lfilter(b_lp, a_lp, w), axis=0)
    t = np.arange(n) / sr
    swell = 0.85 + 0.15 * np.sin(2 * np.pi * (1.0 / 8.75) * t)[:, None]
    bed = bed * swell
    bed = bed / (np.max(np.abs(bed)) + 1e-12) * 0.16
    return _write_stereo_wav(path, bed, sr=sr)


def generate_rain_soundbed(path, duration=35, sr=44100):
    """Smooth calming rain/air ambience without digital click artifacts."""
    n = sr * duration
    rng = np.random.default_rng(202)
    w = rng.standard_normal((n, 2))
    b_lp, a_lp = sig.butter(2, 2600 / (sr / 2), btype="low")
    b_hp, a_hp = sig.butter(2, 240 / (sr / 2), btype="high")
    bed = sig.lfilter(b_hp, a_hp, sig.lfilter(b_lp, a_lp, w), axis=0)
    t = np.arange(n) / sr
    lfo_l = (0.88 + 0.12 * np.sin(2 * np.pi * (2.0 / 35.0) * t))
    lfo_r = (0.88 + 0.12 * np.cos(2 * np.pi * (2.0 / 35.0) * t))
    bed[:, 0] *= lfo_l
    bed[:, 1] *= lfo_r
    bed = bed / (np.max(np.abs(bed)) + 1e-12) * 0.18
    return _write_stereo_wav(path, bed, sr=sr)


def generate_ocean_waves(path, duration=35, sr=44100):
    """Deep, smooth rolling ocean waves ambience."""
    n = sr * duration
    rng = np.random.default_rng(303)
    w = rng.standard_normal((n, 2))
    b_lp, a_lp = sig.butter(2, 1200 / (sr / 2), btype="low")
    b_hp, a_hp = sig.butter(2, 180 / (sr / 2), btype="high")
    bed = sig.lfilter(b_hp, a_hp, sig.lfilter(b_lp, a_lp, w), axis=0)
    t = np.arange(n) / sr
    # Exact integer cycles in 35s (5 cycles of 7.0s) so loop boundary is seamless
    swell = (0.45 + 0.55 * (np.sin(2 * np.pi * (5.0 / 35.0) * t) ** 2))[:, None]
    bed = bed * swell
    bed = bed / (np.max(np.abs(bed)) + 1e-12) * 0.20
    return _write_stereo_wav(path, bed, sr=sr)


def ensure_masjid_impulse_response(force=False):
    os.makedirs(AUDIO_DIR, exist_ok=True)
    ir_path = os.path.join(AUDIO_DIR, "masjid_haram_ir.wav")
    if force or not os.path.exists(ir_path) or os.path.getsize(ir_path) < 10000:
        generate_masjid_impulse_response(ir_path)
    return ir_path


def ensure_all_soundbeds(force=False):
    os.makedirs(AUDIO_DIR, exist_ok=True)
    pad = os.path.join(AUDIO_DIR, "sanctuary_pad_432hz.wav")
    rain = os.path.join(AUDIO_DIR, "rain_soundbed.wav")
    ocean = os.path.join(AUDIO_DIR, "ocean_waves.wav")

    if force or not os.path.exists(pad) or os.path.getsize(pad) < 10000:
        print("Synthesizing Warm Sanctuary Air Soundbed...")
        generate_sanctuary_pad(pad)
    if force or not os.path.exists(rain) or os.path.getsize(rain) < 10000:
        print("Synthesizing Calming Rain Soundbed...")
        generate_rain_soundbed(rain)
    if force or not os.path.exists(ocean) or os.path.getsize(ocean) < 10000:
        print("Synthesizing Deep Ocean Waves Soundbed...")
        generate_ocean_waves(ocean)

    ensure_masjid_impulse_response(force=force)

    return {
        "sanctuary_pad": pad,
        "rain": rain,
        "ocean": ocean,
    }


if __name__ == "__main__":
    res = ensure_all_soundbeds(force=True)
    ir = ensure_masjid_impulse_response(force=True)
    print("All soundbeds + Masjid IR ready:")
    for k, v in res.items():
        print(f"  {k}: {v} ({os.path.getsize(v):,} bytes)")
    print(f"  masjid_ir: {ir} ({os.path.getsize(ir):,} bytes)")
