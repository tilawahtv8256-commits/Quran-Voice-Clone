import { Router, type IRouter } from "express";
import fs from "fs/promises";
import fsSync from "fs";
import path from "path";
import { execFile } from "child_process";
import util from "util";

const execFileAsync = util.promisify(execFile);
const router: IRouter = Router();

const ROOT_DIR = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();

const SCRIPT_PATH = path.resolve(ROOT_DIR, "scripts", "youtube_uploader.py");
const QUEUE_PATH = path.resolve(ROOT_DIR, "data", "autopilot_queue.json");
const TOKEN_PATH = path.resolve(ROOT_DIR, "data", "youtube_token.json");
const CLIENT_SECRET_PATH = path.resolve(ROOT_DIR, "data", "youtube_client_secret.json");

// In-memory uploading tracking
const uploadingSlots = new Set<number>();

// GET /youtube/status
router.get("/youtube/status", async (_req, res) => {
  try {
    const hasSecret = fsSync.existsSync(CLIENT_SECRET_PATH);
    const hasToken = fsSync.existsSync(TOKEN_PATH);

    let queueData: any = {};
    if (fsSync.existsSync(QUEUE_PATH)) {
      queueData = JSON.parse(await fs.readFile(QUEUE_PATH, "utf-8"));
    }
    const autoSchedule = !!queueData.autoScheduleYouTube;

    if (!hasToken && !hasSecret) {
      return res.json({
        connected: false,
        hasSecret: false,
        hasToken: false,
        autoSchedule,
        message: "No YouTube OAuth credentials found."
      });
    }

    // Check live profile via python script
    try {
      const { stdout } = await execFileAsync("python", [SCRIPT_PATH, "--profile"]);
      const profile = JSON.parse(stdout.trim());
      return res.json({
        ...profile,
        hasSecret,
        hasToken,
        autoSchedule,
        uploadingSlots: Array.from(uploadingSlots)
      });
    } catch (pe: any) {
      const errOut = pe.stdout ? JSON.parse(pe.stdout) : { error: pe.message };
      return res.json({
        connected: false,
        hasSecret,
        hasToken,
        autoSchedule,
        error: errOut.error || pe.message,
        uploadingSlots: Array.from(uploadingSlots)
      });
    }
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /youtube/save-credentials
router.post("/youtube/save-credentials", async (req, res) => {
  try {
    const { clientSecretJson, clientId, clientSecret } = req.body;
    let dataToSave: any = null;

    if (clientSecretJson) {
      if (typeof clientSecretJson === "string") {
        dataToSave = JSON.parse(clientSecretJson);
      } else {
        dataToSave = clientSecretJson;
      }
    } else if (clientId && clientSecret) {
      dataToSave = {
        installed: {
          client_id: clientId.trim(),
          client_secret: clientSecret.trim(),
          auth_uri: "https://accounts.google.com/o/oauth2/auth",
          token_uri: "https://oauth2.googleapis.com/token",
          auth_provider_x509_cert_url: "https://www.googleapis.com/oauth2/v1/certs",
          redirect_uris: ["http://127.0.0.1:8080/api/youtube/oauth2callback", "http://localhost:8080/api/youtube/oauth2callback"]
        }
      };
    } else {
      return res.status(400).json({ error: "Please provide either clientSecretJson or clientId + clientSecret." });
    }

    await fs.writeFile(CLIENT_SECRET_PATH, JSON.stringify(dataToSave, null, 2), "utf-8");
    return res.json({ success: true, message: "YouTube client secrets saved successfully." });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /youtube/save-token
router.post("/youtube/save-token", async (req, res) => {
  try {
    const { tokenJson } = req.body;
    if (!tokenJson) {
      return res.status(400).json({ error: "Missing tokenJson payload." });
    }
    const parsed = typeof tokenJson === "string" ? JSON.parse(tokenJson) : tokenJson;
    await fs.writeFile(TOKEN_PATH, JSON.stringify(parsed, null, 2), "utf-8");

    // Verify immediately
    const { stdout } = await execFileAsync("python", [SCRIPT_PATH, "--profile"]);
    const profile = JSON.parse(stdout.trim());
    return res.json({ success: true, profile });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// GET /youtube/auth-url
router.get("/youtube/auth-url", async (_req, res) => {
  try {
    if (!fsSync.existsSync(CLIENT_SECRET_PATH)) {
      return res.status(400).json({ error: "client_secret.json missing. Save credentials first." });
    }
    const { stdout } = await execFileAsync("python", [SCRIPT_PATH, "--auth-url"]);
    const data = JSON.parse(stdout.trim());
    return res.json(data);
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// GET /youtube/oauth2callback
router.get("/youtube/oauth2callback", async (req, res) => {
  const code = req.query.code as string;
  if (!code) {
    return res.status(400).send("<h3>Authorization failed: No authorization code received from Google.</h3>");
  }
  try {
    const { stdout } = await execFileAsync("python", [SCRIPT_PATH, "--exchange-code", code]);
    const profile = JSON.parse(stdout.trim());
    const channelTitle = profile.title || "Your Channel";
    return res.send(`
      <!DOCTYPE html>
      <html>
        <head>
          <title>YouTube Connected | Tilawah TV</title>
          <style>
            body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }
            .card { background: #1e293b; padding: 32px 40px; border-radius: 16px; border: 1px solid #334155; box-shadow: 0 10px 25px rgba(0,0,0,0.5); max-width: 440px; }
            h2 { color: #10b981; margin-bottom: 8px; }
            p { color: #94a3b8; font-size: 14px; line-height: 1.5; }
            .badge { display: inline-block; background: #065f46; color: #34d399; padding: 6px 14px; border-radius: 20px; font-weight: 600; margin: 12px 0; }
          </style>
        </head>
        <body>
          <div class="card">
            <h2>✓ YouTube Connected!</h2>
            <div class="badge">${channelTitle}</div>
            <p>Your channel is now fully authenticated with Tilawah TV Production Suite. You can close this tab and return to the dashboard.</p>
            <script>
              window.opener?.postMessage({ type: 'YOUTUBE_AUTH_SUCCESS', channel: '${channelTitle}' }, '*');
              setTimeout(() => { window.close(); }, 3500);
            </script>
          </div>
        </body>
      </html>
    `);
  } catch (err: any) {
    return res.status(500).send(`<h3>Failed to exchange authorization code:</h3><p>${err.message}</p>`);
  }
});

// POST /youtube/exchange-code
router.post("/youtube/exchange-code", async (req, res) => {
  try {
    const { code } = req.body;
    if (!code) {
      return res.status(400).json({ error: "Missing authorization code." });
    }
    const { stdout } = await execFileAsync("python", [SCRIPT_PATH, "--exchange-code", code.trim()]);
    const profile = JSON.parse(stdout.trim());
    return res.json({ success: true, profile });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /youtube/toggle-auto-schedule
router.post("/youtube/toggle-auto-schedule", async (req, res) => {
  try {
    const { enabled } = req.body;
    if (!fsSync.existsSync(QUEUE_PATH)) {
      return res.status(404).json({ error: "Queue file not found." });
    }
    const qdata = JSON.parse(await fs.readFile(QUEUE_PATH, "utf-8"));
    qdata.autoScheduleYouTube = !!enabled;
    qdata.updatedAt = new Date().toISOString();
    await fs.writeFile(QUEUE_PATH, JSON.stringify(qdata, null, 2), "utf-8");
    return res.json({ success: true, autoSchedule: qdata.autoScheduleYouTube });
  } catch (err) {
    return res.status(500).json({ error: (err as Error).message });
  }
});

// POST /youtube/upload-slot/:slotIndex
router.post("/youtube/upload-slot/:slotIndex", async (req, res) => {
  const slotIdx = parseInt(req.params.slotIndex, 10);
  if (isNaN(slotIdx)) {
    return res.status(400).json({ error: "Invalid slotIndex." });
  }

  if (uploadingSlots.has(slotIdx)) {
    return res.status(409).json({ message: `Slot ${slotIdx} is already uploading.`, status: "uploading" });
  }

  uploadingSlots.add(slotIdx);

  // Run upload asynchronously in background
  (async () => {
    try {
      console.log(`[YouTube] Starting upload & schedule for Slot ${slotIdx}...`);
      const { stdout } = await execFileAsync("python", [SCRIPT_PATH, "--slot", String(slotIdx)]);
      const result = JSON.parse(stdout.trim());
      console.log(`[YouTube] Slot ${slotIdx} upload result:`, result);
    } catch (e: any) {
      console.error(`[YouTube] Slot ${slotIdx} upload failed:`, e.stderr || e.message);
    } finally {
      uploadingSlots.delete(slotIdx);
    }
  })();

  return res.json({
    message: `Slot ${slotIdx} upload & scheduling initiated in background.`,
    status: "uploading",
    slotIndex: slotIdx
  });
});

export default router;
