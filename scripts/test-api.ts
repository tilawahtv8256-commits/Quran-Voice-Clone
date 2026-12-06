import app from "../artifacts/api-server/src/app";
import { Server } from "http";

async function runTests() {
  console.log("=== Islamic Video Studio API Integration Tests ===");
  const server: Server = app.listen(0);
  const address = server.address();
  const port = typeof address === "object" && address ? address.port : 5001;
  const baseUrl = `http://localhost:${port}/api`;

  try {
    // 1. Health check
    console.log("1. Testing GET /api/healthz...");
    const healthRes = await fetch(`${baseUrl}/healthz`);
    if (!healthRes.ok) throw new Error(`Healthcheck failed: ${healthRes.status}`);
    const health = await healthRes.json();
    console.log("   ✓ Healthcheck response:", health);

    // 2. Hardware diagnostic
    console.log("2. Testing GET /api/system/hardware...");
    const hwRes = await fetch(`${baseUrl}/system/hardware`);
    if (!hwRes.ok) throw new Error(`Hardware endpoint failed: ${hwRes.status}`);
    const hw = await hwRes.json();
    console.log("   ✓ Hardware report:", {
      platform: hw.platform,
      device_type: hw.device_type,
      ffmpeg_installed: hw.ffmpeg_installed,
    });

    // 3. Negative test: Create profile without legal consent
    console.log("3. Negative Test: Creating profile without consent (must fail)...");
    const badConsentRes = await fetch(`${baseUrl}/voices`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: "Unauthorized Voice",
        engine: "f5tts_arabic",
        referenceTranscript: "بِسْمِ اللَّهِ",
        isOwnVoice: false,
        allowCloning: false,
        audioBase64: "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQAAAAA=",
      }),
    });
    if (badConsentRes.status === 400) {
      console.log("   ✓ Blocked correctly: Missing consent returned HTTP 400.");
    } else {
      throw new Error(`Expected HTTP 400 but received ${badConsentRes.status}`);
    }

    // 4. Positive test: Create authorized personal voice profile
    console.log("4. Creating authorized personal voice profile...");
    const dummyWavBase64 = "data:audio/wav;base64,UklGRigAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAZGF0YQQAAAAAAP//";
    const createVoiceRes = await fetch(`${baseUrl}/voices`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: "Test Reciter Profile",
        engine: "f5tts_arabic",
        referenceTranscript: "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
        isOwnVoice: true,
        allowCloning: true,
        audioBase64: dummyWavBase64,
      }),
    });
    if (!createVoiceRes.ok) throw new Error(`Voice creation failed: ${createVoiceRes.status}`);
    const voice = await createVoiceRes.json();
    console.log("   ✓ Voice profile created:", { id: voice.id, name: voice.name, status: voice.status });

    // 5. Test voice profile sample generation
    console.log("5. Testing voice profile test generation...");
    const testGenRes = await fetch(`${baseUrl}/voices/${voice.id}/test`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ" }),
    });
    if (!testGenRes.ok) throw new Error(`Test generation failed: ${testGenRes.status}`);
    const testGen = await testGenRes.json();
    console.log("   ✓ Voice test output:", { id: testGen.id, audioUrl: testGen.audioUrl });

    // 6. Submit a Zikr Production Job
    console.log("6. Submitting a Zikr production job...");
    const zikrJobRes = await fetch(`${baseUrl}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profileId: voice.id,
        contentType: "zikr",
        title: "Daily Tasbih Video",
        text: "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ",
        rightsBasis: "OWNED",
        visualTemplate: "nature_particles",
        renderVideo: false,
      }),
    });
    if (!zikrJobRes.ok) throw new Error(`Zikr job creation failed: ${zikrJobRes.status}`);
    const zikrJob = await zikrJobRes.json();
    console.log("   ✓ Zikr job created:", { id: zikrJob.id, status: zikrJob.status, reviewState: zikrJob.reviewState });

    // 7. Submit a Quran Recitation Job (Must trigger Religious Review Gate)
    console.log("7. Submitting Quran recitation job (Must enter needs_review / pending)...");
    const quranJobRes = await fetch(`${baseUrl}/jobs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profileId: voice.id,
        contentType: "quran",
        title: "Surah Al-Fatiha Recitation",
        text: "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
        surahNumber: 1,
        ayahStart: 1,
        ayahEnd: 7,
        edition: "tanzil-uthmani",
        rightsBasis: "OWNED",
        renderVideo: true,
      }),
    });
    if (!quranJobRes.ok) throw new Error(`Quran job creation failed: ${quranJobRes.status}`);
    const quranJob = await quranJobRes.json();
    console.log("   ✓ Quran job state:", {
      id: quranJob.id,
      status: quranJob.status,
      reviewState: quranJob.reviewState,
    });
    if (quranJob.reviewState !== "pending" || quranJob.status !== "needs_review") {
      throw new Error(`Expected reviewState 'pending' and status 'needs_review', got: ${quranJob.reviewState}`);
    }

    // 8. Human Review Gate Approval
    console.log("8. Submitting qualified human Tajweed review approval...");
    const reviewRes = await fetch(`${baseUrl}/jobs/${quranJob.id}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "approve",
        reviewerName: "Qari Ahmad (Authorized Tajweed Reviewer)",
        tajweedChecklist: [
          "Accurate Harakat verified",
          "Makharij correct",
          "Madd & Ghunna observed",
        ],
        notes: "Meticulous pronunciation verified against Tanzil text.",
      }),
    });
    if (!reviewRes.ok) throw new Error(`Review approval failed: ${reviewRes.status}`);
    const approvedJob = await reviewRes.json();
    console.log("   ✓ Review approval recorded:", {
      id: approvedJob.id,
      status: approvedJob.status,
      reviewState: approvedJob.reviewState,
      reviewerName: approvedJob.reviewerName,
    });

    // 9. Inspect Rights Ledger
    console.log("9. Fetching Rights Ledger audit records...");
    const ledgerRes = await fetch(`${baseUrl}/ledger`);
    if (!ledgerRes.ok) throw new Error(`Ledger fetch failed: ${ledgerRes.status}`);
    const ledger = await ledgerRes.json();
    console.log(`   ✓ Rights Ledger contains ${ledger.length} verified records.`);
    console.log("   ✓ Latest record assertion:", ledger[0]?.complianceAssertion);

    console.log("\n>>> ALL 9 INTEGRATION TESTS PASSED SUCCESSFULLY! <<<\n");
  } finally {
    server.close();
  }
}

runTests().catch((err) => {
  console.error("Test failed with error:", err);
  process.exit(1);
});
