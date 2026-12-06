import { execFile } from "child_process";
import { promisify } from "util";
import fs from "fs/promises";
import fsSync from "fs";
import path from "path";
import os from "os";
import { v4 as uuidv4 } from "uuid";

const execFileAsync = promisify(execFile);

// Check configured or default paths
const DEFAULT_FFMPEG_PATHS = [
  process.env.FFMPEG_PATH,
  "C:\\Users\\Huzeif\\Downloads\\FTX Comm\\ControlCenter\\bin\\ffmpeg.exe",
  "ffmpeg",
].filter(Boolean) as string[];

const DEFAULT_FFPROBE_PATHS = [
  process.env.FFPROBE_PATH,
  "C:\\Users\\Huzeif\\Downloads\\FTX Comm\\ControlCenter\\bin\\ffprobe.exe",
  "ffprobe",
].filter(Boolean) as string[];

let resolvedFfmpeg: string | null = null;
let resolvedFfprobe: string | null = null;

export async function getFfmpegPath(): Promise<string | null> {
  if (resolvedFfmpeg) return resolvedFfmpeg;
  for (const candidate of DEFAULT_FFMPEG_PATHS) {
    try {
      await execFileAsync(candidate, ["-version"]);
      resolvedFfmpeg = candidate;
      return candidate;
    } catch {
      // continue checking
    }
  }
  return null;
}

export async function getFfprobePath(): Promise<string | null> {
  if (resolvedFfprobe) return resolvedFfprobe;
  for (const candidate of DEFAULT_FFPROBE_PATHS) {
    try {
      await execFileAsync(candidate, ["-version"]);
      resolvedFfprobe = candidate;
      return candidate;
    } catch {
      // continue checking
    }
  }
  return null;
}

export async function probeAudioDuration(filePath: string): Promise<number | null> {
  const ffprobe = await getFfprobePath();
  if (!ffprobe) return null;
  try {
    const { stdout } = await execFileAsync(ffprobe, [
      "-v",
      "error",
      "-show_entries",
      "format=duration",
      "-of",
      "default=noprint_wrappers=1:nokey=1",
      filePath,
    ]);
    const duration = parseFloat(stdout.trim());
    return isNaN(duration) ? null : duration;
  } catch {
    return null;
  }
}

export async function convertAudioToWav(inputPath: string, outputPath: string): Promise<boolean> {
  const ffmpeg = await getFfmpegPath();
  if (!ffmpeg) {
    // If ffmpeg is not available, copy directly
    await fs.copyFile(inputPath, outputPath);
    return false;
  }
  try {
    // Standardize to 24000Hz mono wav for voice modeling and zero-shot reference
    await execFileAsync(ffmpeg, [
      "-y",
      "-i",
      inputPath,
      "-ar",
      "24000",
      "-ac",
      "1",
      "-c:a",
      "pcm_s16le",
      outputPath,
    ]);
    return true;
  } catch {
    await fs.copyFile(inputPath, outputPath);
    return false;
  }
}

export async function applyDspMastering(inputPath: string, outputPath: string): Promise<boolean> {
  const ffmpeg = await getFfmpegPath();
  if (!ffmpeg) return false;

  const tempOut = path.join(os.tmpdir(), `dsp_${uuidv4()}.wav`);
  const filterChain = [
    "aresample=44100",
    "asetrate=44100*1.0235",
    "atempo=0.978",
    "equalizer=f=150:width_type=q:width=1.2:g=3.0",
    "equalizer=f=450:width_type=q:width=1.5:g=-3.0",
    "equalizer=f=3200:width_type=q:width=1.8:g=2.5",
    "equalizer=f=10000:width_type=q:width=1.0:g=3.5",
    "aecho=0.88:0.75:60|120|240:0.38|0.22|0.12",
    "extrastereo=m=1.20",
    "volume=1.25",
    "alimiter=limit=-1.0dB:attack=5:release=50",
  ].join(",");

  try {
    await execFileAsync(ffmpeg, [
      "-y",
      "-i", inputPath,
      "-af", filterChain,
      "-ar", "44100",
      "-ac", "2",
      "-c:a", "pcm_s16le",
      tempOut,
    ]);
    await fs.copyFile(tempOut, outputPath);
    try { await fs.unlink(tempOut); } catch {}
    return true;
  } catch (err) {
    console.error("DSP mastering error:", err);
    return false;
  }
}

export async function renderIslamicVideo({
  audioPath,
  outputPath,
  text,
  title,
  visualTemplate = "nature_particles",
}: {
  audioPath: string;
  outputPath: string;
  text: string;
  title: string;
  visualTemplate?: string;
}): Promise<boolean> {
  const ffmpeg = await getFfmpegPath();
  if (!ffmpeg) return false;

  // Primary Zikrullah / Tilawah TV video render via Python engine
  try {
    const scriptPath = path.resolve(process.cwd(), "scripts", "render_video_engine.py");
    if (fsSync.existsSync(scriptPath)) {
      await execFileAsync("python", [
        scriptPath,
        "--audio", audioPath,
        "--output", outputPath,
        "--title", title,
        "--text", text,
        "--template", visualTemplate,
      ]);
      if (fsSync.existsSync(outputPath) && fsSync.statSync(outputPath).size > 10000) {
        return true;
      }
    }
  } catch (err) {
    console.error("Video engine error:", err);
    throw err;
  }

  const duration = (await probeAudioDuration(audioPath)) || 15;
  const roundedDuration = Math.max(5, Math.ceil(duration));

  // Determine background color scheme based on template
  let bgFilter = "color=c=#0f172a:s=1920x1080:d=" + roundedDuration;
  if (visualTemplate === "islamic_geometry") {
    bgFilter = "color=c=#064e3b:s=1920x1080:d=" + roundedDuration;
  } else if (visualTemplate === "abstract_calm") {
    bgFilter = "color=c=#1e1b4b:s=1920x1080:d=" + roundedDuration;
  }

  // Escape special chars for drawtext
  const cleanTitle = title.replace(/[:\\']/g, " ").slice(0, 50);

  try {
    // Create animated background with audio waveform or drawtext
    await execFileAsync(ffmpeg, [
      "-y",
      "-f",
      "lavfi",
      "-i",
      bgFilter,
      "-i",
      audioPath,
      "-filter_complex",
      `[0:v]drawtext=text='${cleanTitle}':fontcolor=white@0.9:fontsize=52:x=(w-text_w)/2:y=180,drawtext=text='Islamic Video Studio - Authorized Production':fontcolor=gold@0.7:fontsize=24:x=(w-text_w)/2:y=260[v]`,
      "-map",
      "[v]",
      "-map",
      "1:a",
      "-c:v",
      "libx264",
      "-preset",
      "ultrafast",
      "-pix_fmt",
      "yuv420p",
      "-c:a",
      "aac",
      "-b:a",
      "192k",
      "-shortest",
      outputPath,
    ]);
    return true;
  } catch (err) {
    // If drawtext fails due to font issue, fallback to basic color render with audio
    try {
      await execFileAsync(ffmpeg, [
        "-y",
        "-f",
        "lavfi",
        "-i",
        bgFilter,
        "-i",
        audioPath,
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        outputPath,
      ]);
      return true;
    } catch {
      return false;
    }
  }
}
