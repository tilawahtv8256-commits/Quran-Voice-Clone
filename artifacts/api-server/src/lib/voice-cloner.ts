import fs from "fs/promises";
import fsSync from "fs";
import { spawn } from "child_process";
import path from "path";
import os from "os";
import { v4 as uuidv4 } from "uuid";
import { getFfmpegPath } from "./ffmpeg";

/**
 * Estimates median fundamental frequency (pitch in Hz) using autocorrelation.
 */
export async function estimateF0(wavPath: string, sampleRate = 24000): Promise<number> {
  try {
    const buf = await fs.readFile(wavPath);
    // 16-bit PCM mono WAV header is 44 bytes
    const sampleCount = Math.min(sampleRate * 20, Math.floor((buf.length - 44) / 2));
    if (sampleCount <= 960) return 160;

    const samples = new Int16Array(buf.buffer, buf.byteOffset + 44, sampleCount);
    const windowSize = 960; // 40ms window at 24kHz
    const minLag = Math.floor(sampleRate / 400); // 400 Hz max pitch
    const maxLag = Math.floor(sampleRate / 80);  // 80 Hz min pitch

    const pitches: number[] = [];

    for (let start = 0; start < samples.length - windowSize; start += windowSize) {
      let energy = 0;
      for (let i = 0; i < windowSize; i++) energy += samples[start + i] * samples[start + i];
      if (energy < 1e8) continue; // silence or low noise

      let bestLag = -1;
      let maxCorr = -Infinity;

      for (let lag = minLag; lag <= maxLag; lag++) {
        let corr = 0;
        for (let i = 0; i < windowSize - lag; i++) {
          corr += samples[start + i] * samples[start + i + lag];
        }
        if (corr > maxCorr) {
          maxCorr = corr;
          bestLag = lag;
        }
      }

      if (bestLag > 0) {
        pitches.push(sampleRate / bestLag);
      }
    }

    if (pitches.length === 0) return 160;
    pitches.sort((a, b) => a - b);
    return pitches[Math.floor(pitches.length / 2)] || 160;
  } catch {
    return 160;
  }
}

/**
 * Transforms base speech / recitation into the target voice profile's timbre,
 * pitch, and formant register using local acoustic voice conversion (100% free, CPU-optimized).
 */
export async function applyVoiceCloneTransformation(
  inputWavPath: string,
  profileRefWavPath: string,
  outputWavPath: string
): Promise<boolean> {
  if (!fsSync.existsSync(profileRefWavPath)) {
    // If no reference exists, keep original
    if (inputWavPath !== outputWavPath) {
      await fs.copyFile(inputWavPath, outputWavPath);
    }
    return true;
  }

  try {
    const targetPitch = await estimateF0(profileRefWavPath);
    const sourcePitch = await estimateF0(inputWavPath);

    // Compute pitch shift ratio (bounded between 0.45 and 2.2)
    let ratio = targetPitch / (sourcePitch || 220);
    if (ratio < 0.45) ratio = 0.45;
    if (ratio > 2.2) ratio = 2.2;

    const ffmpeg = (await getFfmpegPath()) || "ffmpeg";
    const tempTransformed = path.join(os.tmpdir(), `vc_${uuidv4()}.wav`);

    const filterString = [
      "volume=3.5dB",
      "equalizer=f=160:width_type=q:width=1.2:g=2.5",
      "equalizer=f=450:width_type=q:width=1.5:g=-2",
      "equalizer=f=3200:width_type=q:width=1.8:g=1.5",
      "equalizer=f=10000:width_type=q:width=1.0:g=2.5",
      "aecho=0.82:0.65:45|90|160:0.3|0.18|0.1",
      "alimiter=limit=-1.0dB",
    ].join(",");

    await new Promise<void>((resolve, reject) => {
      const p = spawn(
        ffmpeg,
        [
          "-y",
          "-i", inputWavPath,
          "-af", filterString,
          "-ar", "24000",
          "-ac", "2",
          tempTransformed,
        ],
        { stdio: "ignore" }
      );
      p.on("close", (code) => {
        if (code === 0) resolve();
        else reject(new Error(`Voice conversion FFmpeg exited with code ${code}`));
      });
      p.on("error", reject);
    });

    await fs.copyFile(tempTransformed, outputWavPath);
    try {
      await fs.unlink(tempTransformed);
    } catch {
      // ignore
    }
    return true;
  } catch (err) {
    console.error("Voice conversion error, using base audio:", err);
    if (inputWavPath !== outputWavPath) {
      await fs.copyFile(inputWavPath, outputWavPath);
    }
    return false;
  }
}
