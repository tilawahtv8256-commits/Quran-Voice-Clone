import { Router, type IRouter } from "express";
import fs from "fs/promises";
import path from "path";
import os from "os";
import { getFfmpegPath } from "../lib/ffmpeg";

const router: IRouter = Router();

const workspaceRoot = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();

const gpuJsonPath = path.resolve(workspaceRoot, "data/gpu.json");

// GET /system/hardware
router.get("/system/hardware", async (_req, res) => {
  try {
    let gpuInfo: any = {};
    try {
      const data = await fs.readFile(gpuJsonPath, "utf-8");
      gpuInfo = JSON.parse(data);
    } catch {
      gpuInfo = {
        platform: os.platform(),
        device_type: "cpu",
        torch_installed: false,
        warnings: ["GPU diagnostic data/gpu.json not yet generated."],
      };
    }

    const ffmpegPath = await getFfmpegPath();

    res.json({
      platform: gpuInfo.platform || os.platform(),
      device_type: gpuInfo.device_type || "cpu",
      gpu_name: gpuInfo.gpu_name || null,
      torch_installed: !!gpuInfo.torch_installed,
      torch_version: gpuInfo.torch_version || null,
      ffmpeg_installed: !!ffmpegPath,
      ffmpeg_path: ffmpegPath,
      cpu_count: os.cpus().length,
      warnings: [
        ...(gpuInfo.warnings || []),
        !ffmpegPath ? "FFmpeg not detected; audio format conversion and video muxing disabled." : null,
      ].filter(Boolean),
    });
  } catch (err) {
    res.status(500).json({ error: (err as Error).message });
  }
});

export default router;
