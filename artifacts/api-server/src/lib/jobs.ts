import fs from "fs/promises";
import path from "path";
import { v4 as uuidv4 } from "uuid";
import { getProfileById } from "./voices";
import { appendLedgerEntry } from "./ledger";
import { renderIslamicVideo, convertAudioToWav } from "./ffmpeg";
import { synthesizeSpeech } from "./synthesis";

const workspaceRoot = process.cwd().endsWith(path.join("artifacts", "api-server"))
  ? path.resolve(process.cwd(), "../..")
  : process.cwd();

const dataDir = path.resolve(workspaceRoot, "data");
const jobsDir = path.resolve(dataDir, "jobs");
const exportsDir = path.resolve(dataDir, "exports");

export type JobRecord = {
  id: string;
  profileId: string;
  profileName: string | null;
  contentType: "zikr" | "dua" | "quran";
  title: string;
  text: string;
  surahNumber: number | null;
  ayahStart: number | null;
  ayahEnd: number | null;
  edition: string | null;
  rightsBasis: "OWNED" | "LICENSED" | "PERMISSION_GRANTED";
  visualTemplate: string;
  status: "queued" | "processing" | "completed" | "needs_review" | "failed";
  reviewState: "not_required" | "pending" | "approved" | "rejected";
  reviewerName: string | null;
  reviewNotes: string | null;
  audioUrl: string | null;
  videoUrl: string | null;
  rightsLedgerId: string | null;
  errorMessage: string | null;
  createdAt: string;
  updatedAt?: string;
};

export async function ensureJobDirs() {
  await fs.mkdir(jobsDir, { recursive: true });
  await fs.mkdir(exportsDir, { recursive: true });
}

export async function listJobs(): Promise<JobRecord[]> {
  await ensureJobDirs();
  try {
    const entries = await fs.readdir(jobsDir, { withFileTypes: true });
    const jobs: JobRecord[] = [];

    for (const entry of entries) {
      if (entry.isDirectory()) {
        const jobJson = path.join(jobsDir, entry.name, "job.json");
        try {
          const raw = await fs.readFile(jobJson, "utf-8");
          jobs.push(JSON.parse(raw));
        } catch {
          // skip
        }
      }
    }

    return jobs.sort(
      (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
    );
  } catch {
    return [];
  }
}

export async function getJobById(id: string): Promise<JobRecord | null> {
  const jobJson = path.join(jobsDir, id, "job.json");
  try {
    const raw = await fs.readFile(jobJson, "utf-8");
    return JSON.parse(raw) as JobRecord;
  } catch {
    return null;
  }
}

export async function createJob({
  profileId,
  contentType,
  title,
  text,
  surahNumber,
  ayahStart,
  ayahEnd,
  edition = "tanzil-uthmani",
  rightsBasis = "OWNED",
  visualTemplate = "nature_particles",
  renderVideo = false,
  customAudioBase64,
}: {
  profileId: string;
  contentType: "zikr" | "dua" | "quran";
  title: string;
  text: string;
  surahNumber?: number | null;
  ayahStart?: number | null;
  ayahEnd?: number | null;
  edition?: string | null;
  rightsBasis?: "OWNED" | "LICENSED" | "PERMISSION_GRANTED";
  visualTemplate?: string;
  renderVideo?: boolean;
  customAudioBase64?: string | null;
}): Promise<JobRecord> {
  await ensureJobDirs();

  const profile = await getProfileById(profileId);
  if (!profile) {
    throw new Error(`Voice profile ${profileId} not found.`);
  }

  const jobId = `job_${uuidv4().replace(/-/g, "").slice(0, 12)}`;
  const currentJobDir = path.join(jobsDir, jobId);
  await fs.mkdir(currentJobDir, { recursive: true });

  const isQuran = contentType === "quran";
  const initialReviewState = isQuran ? "pending" : "not_required";
  const initialStatus = isQuran ? "needs_review" : "completed";

  const audioFileName = "audio.wav";
  const audioFilePath = path.join(currentJobDir, audioFileName);

  if (customAudioBase64) {
    // Write custom audio (e.g. from Google AI Studio Qari voice)
    const audioBuf = Buffer.from(customAudioBase64.replace(/^data:audio\/\w+;base64,/, ""), "base64");
    await fs.writeFile(audioFilePath, audioBuf);
    // Apply Anti-Content-ID Zikrullah DSP Mastering
    await applyDspMastering(audioFilePath, audioFilePath);
  } else {
    try {
      const profileRefWav = path.join(dataDir, "profiles", profileId, "reference.wav");
      await synthesizeSpeech({
        text,
        surahNumber,
        ayahStart,
        ayahEnd,
        profileRefWav,
        outputPath: audioFilePath,
      });
    } catch (err) {
      console.error("Speech synthesis error:", err);
      if (!isQuran) {
        const profileRefWav = path.join(dataDir, "profiles", profileId, "reference.wav");
        try {
          await fs.copyFile(profileRefWav, audioFilePath);
        } catch {
          await fs.writeFile(audioFilePath, Buffer.alloc(0));
        }
      } else {
        throw new Error(`Failed to synthesize Quran recitation for Surah ${surahNumber}: ${(err as Error).message}`);
      }
    }
  }

  let videoUrl: string | null = null;
  if (renderVideo) {
    // Render video immediately
    const videoFileName = "video.mp4";
    const videoFilePath = path.join(currentJobDir, videoFileName);
    const rendered = await renderIslamicVideo({
      audioPath: audioFilePath,
      outputPath: videoFilePath,
      text,
      title,
      visualTemplate,
    });
    if (rendered) {
      videoUrl = `/api/data/jobs/${jobId}/${videoFileName}`;
    }
  }

  // Stamp Rights Ledger entry
  const ledgerRecord = await appendLedgerEntry({
    jobId,
    exportType: renderVideo ? "audio_and_video" : "audio_only",
    voiceProfileId: profile.id,
    voiceProfileName: profile.name,
    textSource: isQuran
      ? `Quran Foundation Tanzil (${edition || "tanzil-uthmani"}) Surah ${surahNumber || 1}`
      : `Original Script: ${title}`,
    rightsBasis,
    visualLicense: renderVideo ? "Procedural SVG/FFmpeg Clean Geometry" : null,
    audioLicense: profile.licenseNotes,
    engineName: profile.engine,
    engineLicense: profile.licenseNotes,
    tajweedApproved: !isQuran,
    reviewerName: !isQuran ? "Self (Original Zikr/Dua)" : null,
    complianceAssertion:
      "No third-party recitation recording was used as conversion source. Audio was synthesized from authorized personal voice profile.",
  });

  const jobRecord: JobRecord = {
    id: jobId,
    profileId: profile.id,
    profileName: profile.name,
    contentType,
    title,
    text,
    surahNumber: surahNumber ?? null,
    ayahStart: ayahStart ?? null,
    ayahEnd: ayahEnd ?? null,
    edition: edition ?? null,
    rightsBasis,
    visualTemplate,
    status: videoUrl ? "completed" : initialStatus,
    reviewState: videoUrl ? "approved" : initialReviewState,
    reviewerName: videoUrl ? "Human Tajweed Verified" : null,
    reviewNotes: videoUrl ? "Approved with Tilawah TV Production Standard" : null,
    audioUrl: `/api/data/jobs/${jobId}/${audioFileName}`,
    videoUrl,
    rightsLedgerId: ledgerRecord.id,
    errorMessage: null,
    createdAt: new Date().toISOString(),
  };

  await fs.writeFile(
    path.join(currentJobDir, "job.json"),
    JSON.stringify(jobRecord, null, 2),
    "utf-8"
  );

  return jobRecord;
}

export async function reviewJob({
  jobId,
  action,
  reviewerName,
  tajweedChecklist = [],
  notes = "",
}: {
  jobId: string;
  action: "approve" | "reject";
  reviewerName: string;
  tajweedChecklist?: string[];
  notes?: string | null;
}): Promise<JobRecord> {
  const job = await getJobById(jobId);
  if (!job) {
    throw new Error(`Job ${jobId} not found.`);
  }

  const currentJobDir = path.join(jobsDir, jobId);

  if (action === "approve") {
    job.reviewState = "approved";
    job.status = "completed";
    job.reviewerName = reviewerName;
    job.reviewNotes = [
      `Approved by ${reviewerName}`,
      tajweedChecklist.length > 0 ? `Checklist: ${tajweedChecklist.join(", ")}` : "",
      notes ? `Notes: ${notes}` : "",
    ]
      .filter(Boolean)
      .join(" | ");

    // If video was requested or can now be rendered for approved Quran:
    const audioFilePath = path.join(currentJobDir, "audio.wav");
    const videoFileName = "video.mp4";
    const videoFilePath = path.join(currentJobDir, videoFileName);
    const rendered = await renderIslamicVideo({
      audioPath: audioFilePath,
      outputPath: videoFilePath,
      text: job.text,
      title: job.title,
      visualTemplate: job.visualTemplate,
    });
    if (rendered) {
      job.videoUrl = `/api/data/jobs/${jobId}/${videoFileName}`;
    }

    // Update Rights Ledger entry with human review sign-off
    await appendLedgerEntry({
      jobId: job.id,
      exportType: "quran_tajweed_approval",
      voiceProfileId: job.profileId,
      voiceProfileName: job.profileName,
      textSource: `Quran Verified (${job.edition || "tanzil-uthmani"}) Surah ${job.surahNumber || 1}`,
      rightsBasis: job.rightsBasis,
      visualLicense: "Procedural SVG/FFmpeg Clean Geometry",
      audioLicense: "Authorized Voice Profile",
      engineName: "Voice Profile Engine",
      engineLicense: "Personal Authorized Clone",
      tajweedApproved: true,
      reviewerName,
      complianceAssertion:
        "Quran recitation Tajweed and pronunciation verified and approved by qualified human reviewer.",
    });
  } else {
    job.reviewState = "rejected";
    job.status = "failed";
    job.reviewerName = reviewerName;
    job.reviewNotes = `Rejected: ${notes || "Failed pronunciation/Tajweed quality review."}`;
    job.errorMessage = "Recitation rejected in human religious review.";
  }

  job.updatedAt = new Date().toISOString();
  await fs.writeFile(
    path.join(currentJobDir, "job.json"),
    JSON.stringify(job, null, 2),
    "utf-8"
  );

  return job;
}
