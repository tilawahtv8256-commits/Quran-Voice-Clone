import { Router, type IRouter } from "express";
import fs from "fs/promises";
import fsSync from "fs";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import {
  listJobs,
  getJobById,
  createJob,
  reviewJob,
} from "../lib/jobs";

const execFileAsync = promisify(execFile);

const router: IRouter = Router();

// GET /jobs
router.get("/jobs", async (_req, res) => {
  try {
    const jobs = await listJobs();
    return res.json(jobs);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /jobs
router.post("/jobs", async (req, res) => {
  try {
    const {
      profileId,
      contentType,
      title,
      text,
      surahNumber,
      ayahStart,
      ayahEnd,
      edition,
      rightsBasis,
      visualTemplate,
      renderVideo,
      customAudioBase64,
    } = req.body;

    if (!profileId || !contentType || !title || !text) {
      return res.status(400).json({
        error: "Missing required fields (profileId, contentType, title, text).",
      });
    }

    const job = await createJob({
      profileId,
      contentType,
      title,
      text,
      surahNumber,
      ayahStart,
      ayahEnd,
      edition,
      rightsBasis,
      visualTemplate,
      renderVideo,
      customAudioBase64,
    });

    return res.status(201).json(job);
  } catch (err) {
    return res.status(400).json({ error: (err as Error).message });
  }
});

// GET /jobs/:id
router.get("/jobs/:id", async (req, res) => {
  try {
    const job = await getJobById(req.params.id);
    if (!job) {
      return res.status(404).json({ error: "Job not found." });
    }
    return res.json(job);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /jobs/:id/review
router.post("/jobs/:id/review", async (req, res) => {
  try {
    const { action, reviewerName, tajweedChecklist, notes } = req.body;
    if (!action || !reviewerName) {
      return res.status(400).json({
        error: "Reviewer action ('approve' | 'reject') and reviewerName are required.",
      });
    }

    const job = await reviewJob({
      jobId: req.params.id,
      action,
      reviewerName,
      tajweedChecklist,
      notes,
    });

    return res.json(job);
  } catch (err) {
    return res.status(400).json({ error: (err as Error).message });
  }
});

// GET /jobs/:id/youtube-package
router.get("/jobs/:id/youtube-package", async (req, res) => {
  try {
    const pkgPath = path.resolve(process.cwd(), "data", "jobs", req.params.id, "youtube_package.json");
    if (fsSync.existsSync(pkgPath)) {
      const data = JSON.parse(await fs.readFile(pkgPath, "utf-8"));
      return res.json(data);
    }
    return res.status(404).json({ error: "YouTube package not found." });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /jobs/:id/youtube-package
router.post("/jobs/:id/youtube-package", async (req, res) => {
  try {
    const jobId = req.params.id;
    const scriptPath = path.resolve(process.cwd(), "scripts", "generate_youtube_package.py");
    await execFileAsync("python", [scriptPath, jobId]);
    const pkgPath = path.resolve(process.cwd(), "data", "jobs", jobId, "youtube_package.json");
    if (fsSync.existsSync(pkgPath)) {
      const data = JSON.parse(await fs.readFile(pkgPath, "utf-8"));
      return res.json(data);
    }
    return res.status(500).json({ error: "Failed to generate YouTube package." });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

export default router;
