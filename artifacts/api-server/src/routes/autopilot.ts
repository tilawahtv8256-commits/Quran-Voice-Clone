import { Router, type IRouter } from "express";
import fs from "fs/promises";
import fsSync from "fs";
import path from "path";
import { execFile, spawn, spawnSync } from "child_process";

const router: IRouter = Router();

const queuePath = path.resolve(process.cwd(), "data", "autopilot_queue.json");
const scriptPath = path.resolve(process.cwd(), "scripts", "autopilot_orchestrator.py");

const activeSlots = new Set<string>();
let isBatchRunning = false;

// GET /autopilot/queue
router.get("/autopilot/queue", async (_req, res) => {
  try {
    if (!fsSync.existsSync(queuePath)) {
      return res.status(404).json({ error: "Queue file not found." });
    }
    const data = JSON.parse(await fs.readFile(queuePath, "utf-8"));
    return res.json(data);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /autopilot/trigger-slot/:slotIndex
router.post("/autopilot/trigger-slot/:slotIndex", async (req, res) => {
  try {
    const slotIdx = req.params.slotIndex;
    if (activeSlots.has(slotIdx)) {
      return res.status(409).json({
        message: `Slot ${slotIdx} is already rendering in the background.`,
        slotIndex: parseInt(slotIdx, 10),
        status: "rendering",
      });
    }

    activeSlots.add(slotIdx);
    const proc = spawn("python", [scriptPath, "--slot", slotIdx, "--force"], {
      detached: true,
      stdio: "ignore",
    });
    proc.unref();

    proc.on("close", () => {
      activeSlots.delete(slotIdx);
    });

    return res.json({
      message: `Triggered background render for Slot ${slotIdx}.`,
      slotIndex: parseInt(slotIdx, 10),
      status: "rendering",
    });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /autopilot/trigger-batch
router.post("/autopilot/trigger-batch", async (_req, res) => {
  try {
    if (isBatchRunning) {
      return res.status(409).json({
        message: "Daily 6 batch is already in progress.",
        status: "rendering",
      });
    }

    isBatchRunning = true;
    const proc = spawn("python", [scriptPath, "--slot", "all"], {
      detached: true,
      stdio: "ignore",
    });
    proc.unref();

    proc.on("close", () => {
      isBatchRunning = false;
    });

    return res.json({
      message: "Triggered Daily 6-Autopilot Batch in background.",
      status: "rendering",
    });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /autopilot/update-slot
router.post("/autopilot/update-slot", async (req, res) => {
  try {
    const { slotIndex, surahNumber, surahEnglish, surahArabic, preset } = req.body;
    if (!fsSync.existsSync(queuePath)) {
      return res.status(404).json({ error: "Queue file not found." });
    }
    const data = JSON.parse(await fs.readFile(queuePath, "utf-8"));
    const slot = data.slots.find((s: any) => s.slotIndex === slotIndex);
    if (!slot) {
      return res.status(404).json({ error: `Slot ${slotIndex} not found.` });
    }

    if (surahNumber) slot.surahNumber = surahNumber;
    if (surahEnglish) slot.surahEnglish = surahEnglish;
    if (surahArabic) slot.surahArabic = surahArabic;
    if (preset) slot.preset = preset;
    slot.status = "pending";
    slot.jobId = null;
    slot.videoUrl = null;
    slot.thumbnailUrl = null;
    slot.youtubePackage = null;

    data.updatedAt = new Date().toISOString();
    await fs.writeFile(queuePath, JSON.stringify(data, null, 2), "utf-8");

    return res.json({ success: true, slot });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /autopilot/advance-day
router.post("/autopilot/advance-day", async (_req, res) => {
  try {
    const advanceScript = path.resolve(process.cwd(), "scripts", "advance_daily_queue.py");
    const proc = spawnSync("python", [advanceScript], { encoding: "utf-8" });
    if (proc.status !== 0) {
      return res.status(500).json({ error: proc.stderr || "Failed to advance daily queue." });
    }
    const data = JSON.parse(await fs.readFile(queuePath, "utf-8"));
    return res.json({ message: "Daily queue successfully advanced to next calendar day.", queue: data });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /autopilot/set-slot-qari
router.post("/autopilot/set-slot-qari", async (req, res) => {
  try {
    const { slotIndex, qari, qariName } = req.body;
    if (!fsSync.existsSync(queuePath)) {
      return res.status(404).json({ error: "Queue file not found." });
    }
    const data = JSON.parse(await fs.readFile(queuePath, "utf-8"));
    const slot = data.slots.find((s: any) => s.slotIndex === slotIndex);
    if (!slot) {
      return res.status(404).json({ error: `Slot ${slotIndex} not found.` });
    }
    if (qari) slot.qari = qari;
    if (qariName) slot.qariName = qariName;
    slot.status = "pending";
    slot.jobId = null;
    slot.videoUrl = null;
    slot.thumbnailUrl = null;
    slot.youtubePackage = null;

    data.updatedAt = new Date().toISOString();
    await fs.writeFile(queuePath, JSON.stringify(data, null, 2), "utf-8");
    return res.json({ success: true, slot });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

import util from "util";
const execFileAsync = util.promisify(execFile);

function findExistingZipForSlot(slotIdx: string | number): string | null {
  const jobsDir = path.resolve(process.cwd(), "data", "jobs");
  if (!fsSync.existsSync(jobsDir)) return null;
  const dirs = fsSync.readdirSync(jobsDir).filter((d) => d.startsWith(`job_slot_${slotIdx}_`));
  for (const d of dirs) {
    const fullDir = path.join(jobsDir, d);
    try {
      if (!fsSync.statSync(fullDir).isDirectory()) continue;
      const zips = fsSync.readdirSync(fullDir).filter((f) => f.endsWith(".zip"));
      if (zips.length > 0) {
        const sorted = zips
          .map((f) => path.join(fullDir, f))
          .sort((a, b) => fsSync.statSync(b).mtimeMs - fsSync.statSync(a).mtimeMs);
        return sorted[0];
      }
    } catch {
      continue;
    }
  }
  return null;
}

// GET /autopilot/download-package/:slotIndex
router.get("/autopilot/download-package/:slotIndex", async (req, res) => {
  try {
    const slotIdx = req.params.slotIndex;
    
    // 1. Instant download if zip already exists
    const existing = findExistingZipForSlot(slotIdx);
    if (existing && fsSync.existsSync(existing)) {
      const filename = path.basename(existing);
      res.setHeader("Content-Disposition", `attachment; filename="${filename}"`);
      return res.download(existing, filename);
    }

    // 2. Generate asynchronously without blocking event loop
    const zipScript = path.resolve(process.cwd(), "scripts", "create_youtube_zip.py");
    const { stdout, stderr } = await execFileAsync("python", [zipScript, "--slot", String(slotIdx)]);
    const lines = stdout.trim().replace(/\r/g, "").split("\n");
    const zipPath = lines[lines.length - 1].trim();

    if (!zipPath || !fsSync.existsSync(zipPath)) {
      return res.status(404).json({ error: stderr || "ZIP package not found on disk." });
    }

    const filename = path.basename(zipPath);
    res.setHeader("Content-Disposition", `attachment; filename="${filename}"`);
    return res.download(zipPath, filename);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

export default router;
