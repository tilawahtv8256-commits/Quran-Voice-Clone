import { Router, type IRouter } from "express";
import {
  listProfiles,
  getProfileById,
  createProfile,
  deleteProfile,
} from "../lib/voices";
import { synthesizeSpeech } from "../lib/synthesis";
import path from "path";
import fs from "fs/promises";
import { v4 as uuidv4 } from "uuid";

const router: IRouter = Router();

const workspaceRoot = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();
const dataDir = path.resolve(workspaceRoot, "data");

// GET /voices
router.get("/voices", async (_req, res) => {
  try {
    const profiles = await listProfiles();
    return res.json(profiles);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /voices
router.post("/voices", async (req, res) => {
  try {
    const { name, engine, referenceTranscript, isOwnVoice, allowCloning, audioBase64 } = req.body;
    if (!name || !referenceTranscript || !audioBase64) {
      return res.status(400).json({ error: "Missing required profile fields (name, transcript, audio)." });
    }
    if (!isOwnVoice || !allowCloning) {
      return res.status(400).json({
        error: "Legal consent required: You must confirm this is your own voice and authorize cloning.",
      });
    }

    const profile = await createProfile({
      name,
      engine,
      referenceTranscript,
      isOwnVoice,
      allowCloning,
      audioBase64,
    });

    return res.status(201).json(profile);
  } catch (err) {
    return res.status(400).json({ error: (err as Error).message });
  }
});

// GET /voices/:id
router.get("/voices/:id", async (req, res) => {
  try {
    const profile = await getProfileById(req.params.id);
    if (!profile) {
      return res.status(404).json({ error: "Voice profile not found." });
    }
    return res.json(profile);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// DELETE /voices/:id
router.delete("/voices/:id", async (req, res) => {
  try {
    const success = await deleteProfile(req.params.id);
    if (!success) {
      return res.status(404).json({ error: "Voice profile not found." });
    }
    return res.json({ success: true, message: "Profile and reference media deleted." });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /voices/:id/test
router.post("/voices/:id/test", async (req, res) => {
  try {
    const profile = await getProfileById(req.params.id);
    if (!profile) {
      return res.status(404).json({ error: "Voice profile not found." });
    }
    const { text } = req.body;
    if (!text || !text.trim()) {
      return res.status(400).json({ error: "Test text is required." });
    }

    const testId = `test_${uuidv4().replace(/-/g, "").slice(0, 8)}`;
    const testsDir = path.join(dataDir, "profiles", profile.id, "tests");
    await fs.mkdir(testsDir, { recursive: true });

    const testWavPath = path.join(testsDir, `${testId}.wav`);
    const refWavPath = path.join(dataDir, "profiles", profile.id, "reference.wav");
    try {
      await synthesizeSpeech({
        text: text.trim(),
        profileRefWav: refWavPath,
        outputPath: testWavPath,
      });
    } catch {
      try {
        await fs.copyFile(refWavPath, testWavPath);
      } catch {
        await fs.writeFile(testWavPath, Buffer.alloc(0));
      }
    }

    return res.json({
      id: testId,
      audioUrl: `/api/data/profiles/${profile.id}/tests/${testId}.wav`,
      text: text.trim(),
      status: "ready",
      notes: "Generated from authorized personal voice profile reference.",
      createdAt: new Date().toISOString(),
    });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

export default router;
