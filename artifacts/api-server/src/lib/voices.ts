import fs from "fs/promises";
import path from "path";
import { v4 as uuidv4 } from "uuid";
import { convertAudioToWav, probeAudioDuration } from "./ffmpeg";

const workspaceRoot = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();

const dataDir = path.resolve(workspaceRoot, "data");
const profilesDir = path.resolve(dataDir, "profiles");

export type VoiceConsent = {
  isOwnVoice: boolean;
  allowCloning: boolean;
  signedAt: string;
};

export type VoiceProfileMeta = {
  id: string;
  name: string;
  engine: string;
  status: "draft" | "validated" | "ready" | "rejected";
  createdAt: string;
  referenceAudioUrl: string;
  referenceTranscript: string;
  durationSeconds: number | null;
  licenseNotes: string;
  consent: VoiceConsent;
};

export async function ensureProfilesDir() {
  await fs.mkdir(profilesDir, { recursive: true });
}

export async function listProfiles(): Promise<VoiceProfileMeta[]> {
  await ensureProfilesDir();
  try {
    const entries = await fs.readdir(profilesDir, { withFileTypes: true });
    const profiles: VoiceProfileMeta[] = [];

    for (const entry of entries) {
      if (entry.isDirectory()) {
        const metaPath = path.join(profilesDir, entry.name, "meta.json");
        try {
          const raw = await fs.readFile(metaPath, "utf-8");
          profiles.push(JSON.parse(raw));
        } catch {
          // skip invalid or empty directory
        }
      }
    }

    return profiles.sort(
      (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
    );
  } catch {
    return [];
  }
}

export async function getProfileById(id: string): Promise<VoiceProfileMeta | null> {
  const metaPath = path.join(profilesDir, id, "meta.json");
  try {
    const raw = await fs.readFile(metaPath, "utf-8");
    return JSON.parse(raw) as VoiceProfileMeta;
  } catch {
    return null;
  }
}

export async function createProfile({
  name,
  engine = "f5tts_arabic",
  referenceTranscript,
  isOwnVoice,
  allowCloning,
  audioBase64,
}: {
  name: string;
  engine?: string;
  referenceTranscript: string;
  isOwnVoice: boolean;
  allowCloning: boolean;
  audioBase64: string;
}): Promise<VoiceProfileMeta> {
  if (!isOwnVoice || !allowCloning) {
    throw new Error(
      "Explicit consent is mandatory: You must confirm this is your own voice and authorize cloning for production."
    );
  }

  const profileId = `vp_${uuidv4().replace(/-/g, "").slice(0, 12)}`;
  const profileDir = path.join(profilesDir, profileId);
  await fs.mkdir(profileDir, { recursive: true });

  // Decode audio Base64/DataURL cleanly by splitting at comma
  const base64Data = audioBase64.includes(",")
    ? audioBase64.substring(audioBase64.indexOf(",") + 1)
    : audioBase64;

  const mimeMatch = audioBase64.match(/^data:audio\/([a-zA-Z0-9._-]+)/);
  let ext = "bin";
  if (mimeMatch) {
    const rawSubtype = mimeMatch[1].toLowerCase();
    if (rawSubtype.includes("wav")) ext = "wav";
    else if (rawSubtype.includes("m4a") || rawSubtype.includes("mp4")) ext = "m4a";
    else if (rawSubtype.includes("mp3") || rawSubtype.includes("mpeg")) ext = "mp3";
    else if (rawSubtype.includes("ogg")) ext = "ogg";
    else if (rawSubtype.includes("webm")) ext = "webm";
    else if (rawSubtype.includes("flac")) ext = "flac";
    else if (rawSubtype.includes("aac")) ext = "aac";
  }

  const tempInputPath = path.join(profileDir, `temp_upload.${ext}`);
  const referenceWavPath = path.join(profileDir, "reference.wav");
  const transcriptPath = path.join(profileDir, "reference.txt");
  const consentPath = path.join(profileDir, "consent.json");
  const metaPath = path.join(profileDir, "meta.json");

  await fs.writeFile(tempInputPath, Buffer.from(base64Data, "base64"));
  await fs.writeFile(transcriptPath, referenceTranscript.trim(), "utf-8");

  // Preprocess audio to standardized 24kHz mono PCM WAV
  await convertAudioToWav(tempInputPath, referenceWavPath);
  try {
    await fs.unlink(tempInputPath);
  } catch {
    // ignore
  }

  const durationSeconds = await probeAudioDuration(referenceWavPath);

  const consent: VoiceConsent = {
    isOwnVoice,
    allowCloning,
    signedAt: new Date().toISOString(),
  };

  await fs.writeFile(consentPath, JSON.stringify(consent, null, 2), "utf-8");

  const meta: VoiceProfileMeta = {
    id: profileId,
    name,
    engine,
    status: "ready",
    createdAt: new Date().toISOString(),
    referenceAudioUrl: `/api/data/profiles/${profileId}/reference.wav`,
    referenceTranscript: referenceTranscript.trim(),
    durationSeconds: durationSeconds ? Math.round(durationSeconds * 10) / 10 : null,
    licenseNotes:
      engine === "f5tts_arabic"
        ? "F5-TTS official weights are CC-BY-NC (Non-Commercial). Not approved for monetized commercial production without separate licensing."
        : "Standard voice profile licensing applies.",
    consent,
  };

  await fs.writeFile(metaPath, JSON.stringify(meta, null, 2), "utf-8");
  return meta;
}

export async function deleteProfile(id: string): Promise<boolean> {
  const profileDir = path.join(profilesDir, id);
  try {
    await fs.rm(profileDir, { recursive: true, force: true });
    return true;
  } catch {
    return false;
  }
}
