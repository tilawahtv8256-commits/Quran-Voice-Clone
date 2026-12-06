import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Progress } from "@/components/ui/progress";
import { Switch } from "@/components/ui/switch";
import { Input } from "@/components/ui/input";
import { Avatar, AvatarImage, AvatarFallback } from "@/components/ui/avatar";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Flame,
  Sparkles,
  Clock,
  Play,
  Video,
  Download,
  Copy,
  Check,
  Loader2,
  RefreshCw,
  Image as ImageIcon,
  CheckCircle2,
  ShieldCheck,
  Radio,
  FileText,
  Tag,
  ChevronDown,
  ChevronUp,
  Share2,
  CalendarDays,
  CalendarCheck2,
  Archive,
  Mic,
  RotateCw,
  Youtube,
  ExternalLink,
  UploadCloud,
  Settings,
  Key,
  Globe,
} from "lucide-react";
import { useToast } from "@/hooks/use-toast";

interface YouTubeProfile {
  connected: boolean;
  hasSecret?: boolean;
  hasToken?: boolean;
  autoSchedule?: boolean;
  channelId?: string;
  title?: string;
  customUrl?: string;
  avatarUrl?: string;
  subscriberCount?: string;
  videoCount?: string;
  uploadingSlots?: number[];
  error?: string;
}

interface AutopilotSlot {
  slotIndex: number;
  time: string;
  category: string;
  surahNumber: number;
  surahEnglish: string;
  surahArabic: string;
  preset: string;
  targetPublishTime: string;
  qari?: string;
  qariName?: string;
  status: "pending" | "rendering" | "ready" | "failed";
  progress?: number;
  stage?: string;
  jobId: string | null;
  videoUrl: string | null;
  thumbnailUrl: string | null;
  youtubePackage: {
    recommendedTitle?: string;
    titles?: string[];
    description?: string;
    tags?: string[];
    tagsString?: string;
  } | null;
  youtubeUpload?: {
    videoId: string;
    watchUrl: string;
    studioUrl: string;
    status: string;
    publishAt: string | null;
    uploadedAt: string;
  } | null;
}

interface AutopilotQueue {
  activeDate: string;
  updatedAt: string;
  totalDailySlots: number;
  slots: AutopilotSlot[];
}

const PRESET_LABELS: Record<string, { label: string; color: string; desc: string }> = {
  morning_barakah: {
    label: "Morning Barakah",
    color: "bg-amber-500/10 text-amber-600 border-amber-500/30",
    desc: "1.018x • Golden Sunset • Madinah Hall",
  },
  two_oceans: {
    label: "Two Oceans (Barzakh)",
    color: "bg-cyan-500/10 text-cyan-600 border-cyan-500/30",
    desc: "0.985x • Turquoise Ocean • Ocean Reverb",
  },
  rain_sleep: {
    label: "Rain Sleep Sanctuary",
    color: "bg-emerald-500/10 text-emerald-600 border-emerald-500/30",
    desc: "0.965x • Rainy Forest • Soft Rain Soundbed",
  },
  night_moon: {
    label: "Night Moon & Peaks",
    color: "bg-indigo-500/10 text-indigo-600 border-indigo-500/30",
    desc: "0.970x • Snowy Moon • Grand Haram Reverb",
  },
  nature_particles: {
    label: "Sanctuary Standard",
    color: "bg-purple-500/10 text-purple-600 border-purple-500/30",
    desc: "0.978x • Cosmic Amber • Dynamic Master",
  },
};

const QARI_OPTIONS = [
  { id: "ar.alafasy", name: "Sheikh Mishary Rashid Alafasy", short: "Mishary Alafasy" },
  { id: "ar.mahermuaiqly", name: "Sheikh Maher Al-Muaiqly", short: "Maher Al-Muaiqly" },
  { id: "ar.minshawi", name: "Sheikh Muhammad Siddiq Al-Minshawi", short: "Al-Minshawi" },
  { id: "ar.ahmedajamy", name: "Sheikh Ahmed Al-Ajmi", short: "Ahmed Al-Ajmi" },
  { id: "ar.shaatree", name: "Sheikh Abu Bakr Ash-Shaatree", short: "Ash-Shaatree" },
  { id: "ar.muhammadayyoub", name: "Sheikh Muhammad Ayyub", short: "Muhammad Ayyub" },
  { id: "ar.husary", name: "Sheikh Mahmoud Khalil Al-Husary", short: "Al-Husary" },
  { id: "ar.hudhaify", name: "Sheikh Ali Al-Hudhaify", short: "Al-Hudhaify" },
];

export function AutopilotView() {
  const { toast } = useToast();
  const [queue, setQueue] = useState<AutopilotQueue | null>(null);
  const [batchRunning, setBatchRunning] = useState(false);
  const [slotRendering, setSlotRendering] = useState<number | null>(null);
  const [advancingDay, setAdvancingDay] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [expandedSeoSlots, setExpandedSeoSlots] = useState<Record<number, boolean>>({});
  const [openQariSelector, setOpenQariSelector] = useState<number | null>(null);
  const [downloadingZipSlot, setDownloadingZipSlot] = useState<number | null>(null);

  // YouTube Auto-Scheduler States
  const [ytProfile, setYtProfile] = useState<YouTubeProfile | null>(null);
  const [isYtModalOpen, setIsYtModalOpen] = useState(false);
  const [ytSecretJson, setYtSecretJson] = useState("");
  const [ytClientId, setYtClientId] = useState("");
  const [ytClientSecret, setYtClientSecret] = useState("");
  const [ytAuthCode, setYtAuthCode] = useState("");
  const [ytSavingCreds, setYtSavingCreds] = useState(false);
  const [ytAuthUrlLoading, setYtAuthUrlLoading] = useState(false);
  const [uploadingYtSlots, setUploadingYtSlots] = useState<Record<number, boolean>>({});

  const toggleSeoExpand = (slotIndex: number) => {
    setExpandedSeoSlots((prev) => ({
      ...prev,
      [slotIndex]: !prev[slotIndex],
    }));
  };

  const fetchQueue = async () => {
    try {
      const res = await fetch("/api/autopilot/queue");
      if (res.ok) {
        const data = await res.json();
        setQueue(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchYtProfile = async () => {
    try {
      const res = await fetch("/api/youtube/status");
      if (res.ok) {
        const data = await res.json();
        setYtProfile(data);
        if (data.uploadingSlots) {
          const map: Record<number, boolean> = {};
          data.uploadingSlots.forEach((s: number) => { map[s] = true; });
          setUploadingYtSlots(map);
        }
      }
    } catch (e) {
      console.error("Failed to fetch YouTube status:", e);
    }
  };

  useEffect(() => {
    fetchQueue();
    fetchYtProfile();

    const handleMsg = (ev: MessageEvent) => {
      if (ev.data?.type === "YOUTUBE_AUTH_SUCCESS") {
        toast({
          title: "YouTube Channel Connected! 🎉",
          description: `Successfully authenticated ${ev.data.channel || "your channel"} for automated uploads.`,
        });
        fetchYtProfile();
        setIsYtModalOpen(false);
      }
    };
    window.addEventListener("message", handleMsg);
    return () => window.removeEventListener("message", handleMsg);
  }, []);

  // Poll while any slot is rendering or uploading
  useEffect(() => {
    const isAnyRendering = queue?.slots.some((s) => s.status === "rendering");
    const isAnyUploading = Object.values(uploadingYtSlots).some(Boolean);
    if (!isAnyRendering && !isAnyUploading && !batchRunning && slotRendering === null) return;

    const interval = setInterval(() => {
      fetchQueue();
      if (isAnyUploading) fetchYtProfile();
    }, 2500);
    return () => clearInterval(interval);
  }, [queue, batchRunning, slotRendering, uploadingYtSlots]);

  const handleToggleAutoSchedule = async (checked: boolean) => {
    try {
      const res = await fetch("/api/youtube/toggle-auto-schedule", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: checked }),
      });
      if (res.ok) {
        toast({
          title: checked ? "Auto-Schedule Enabled" : "Auto-Schedule Disabled",
          description: checked
            ? "Videos will automatically upload and schedule to YouTube as soon as they finish rendering."
            : "Automatic YouTube upload paused.",
        });
        fetchYtProfile();
      }
    } catch (e) {
      toast({
        title: "Toggle failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    }
  };

  const handleUploadSlotToYouTube = async (slot: AutopilotSlot) => {
    try {
      setUploadingYtSlots((prev) => ({ ...prev, [slot.slotIndex]: true }));
      toast({
        title: "YouTube Upload Initiated",
        description: `Uploading Surah ${slot.surahEnglish} (1080p Video + Thumbnail + Chapters) & scheduling for ${slot.time}...`,
      });

      const res = await fetch(`/api/youtube/upload-slot/${slot.slotIndex}`, {
        method: "POST",
      });

      if (res.ok) {
        // Will be refreshed by polling
        fetchQueue();
        fetchYtProfile();
      } else {
        const errData = await res.json();
        throw new Error(errData.error || "Failed to start upload");
      }
    } catch (e) {
      setUploadingYtSlots((prev) => ({ ...prev, [slot.slotIndex]: false }));
      toast({
        title: "YouTube Upload Failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    }
  };

  const handleOpenOAuthUrl = async () => {
    try {
      setYtAuthUrlLoading(true);
      const res = await fetch("/api/youtube/auth-url");
      const data = await res.json();
      if (res.ok && data.authUrl) {
        const width = 600;
        const height = 700;
        const left = window.screen.width / 2 - width / 2;
        const top = window.screen.height / 2 - height / 2;
        window.open(
          data.authUrl,
          "YouTubeOAuth",
          `toolbar=no, location=no, directories=no, status=no, menubar=no, scrollbars=yes, resizable=yes, copyhistory=no, width=${width}, height=${height}, top=${top}, left=${left}`
        );
      } else {
        throw new Error(data.error || "Could not generate auth URL");
      }
    } catch (e) {
      toast({
        title: "OAuth Generation Failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setYtAuthUrlLoading(false);
    }
  };

  const handleSaveClientSecrets = async () => {
    try {
      setYtSavingCreds(true);
      const res = await fetch("/api/youtube/save-credentials", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          clientSecretJson: ytSecretJson.trim() || undefined,
          clientId: ytClientId.trim() || undefined,
          clientSecret: ytClientSecret.trim() || undefined,
        }),
      });

      if (res.ok) {
        toast({
          title: "Client Credentials Saved",
          description: "Google OAuth credentials saved. Now click 'Authorize Tilawah TV Channel'.",
        });
        fetchYtProfile();
      } else {
        const err = await res.json();
        throw new Error(err.error || "Failed to save credentials");
      }
    } catch (e) {
      toast({
        title: "Save Failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setYtSavingCreds(false);
    }
  };

  const handleExchangeAuthCode = async () => {
    try {
      setYtSavingCreds(true);
      const res = await fetch("/api/youtube/exchange-code", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: ytAuthCode.trim() }),
      });

      if (res.ok) {
        const data = await res.json();
        toast({
          title: "Channel Connected!",
          description: `Successfully linked ${data.profile?.title || "your channel"}!`,
        });
        setIsYtModalOpen(false);
        fetchYtProfile();
      } else {
        const err = await res.json();
        throw new Error(err.error || "Failed to verify authorization code");
      }
    } catch (e) {
      toast({
        title: "Verification Failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setYtSavingCreds(false);
    }
  };

  const handleTriggerBatch = async () => {
    try {
      setBatchRunning(true);
      const res = await fetch("/api/autopilot/trigger-batch", { method: "POST" });
      if (res.ok) {
        toast({
          title: "Daily 6-Autopilot Batch Triggered",
          description: "Rendering 6 slots sequentially in background with anti-claim mastering.",
        });
        fetchQueue();
      }
    } catch (e) {
      toast({
        title: "Trigger Failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setTimeout(() => setBatchRunning(false), 2000);
    }
  };

  const handleTriggerSlot = async (slotIdx: number) => {
    try {
      setSlotRendering(slotIdx);
      const res = await fetch(`/api/autopilot/trigger-slot/${slotIdx}`, { method: "POST" });
      if (res.ok) {
        toast({
          title: `Slot ${slotIdx} Started`,
          description: "Rendering video, 1080p photographic thumbnail, and Claude-YouTube SEO.",
        });
        fetchQueue();
      }
    } catch (e) {
      toast({
        title: "Slot trigger failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setTimeout(() => setSlotRendering(null), 2500);
    }
  };

  const handleAdvanceDay = async () => {
    try {
      setAdvancingDay(true);
      const res = await fetch("/api/autopilot/advance-day", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        toast({
          title: "Schedule Advanced to Next Day",
          description: `Active Broadcast Date: ${data.queue?.activeDate || "Advanced"}. Slots rotated across the 114 Surahs and Qari pool.`,
        });
        fetchQueue();
      }
    } catch (e) {
      toast({
        title: "Advance Day Failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setAdvancingDay(false);
    }
  };

  const handleSetQari = async (slotIndex: number, qariId: string) => {
    const q = QARI_OPTIONS.find((item) => item.id === qariId);
    if (!q) return;
    try {
      const res = await fetch("/api/autopilot/set-slot-qari", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          slotIndex,
          qari: q.id,
          qariName: q.name,
        }),
      });
      if (res.ok) {
        toast({
          title: "Qari Assigned",
          description: `Slot ${slotIndex} now assigned to ${q.short}.`,
        });
        setOpenQariSelector(null);
        fetchQueue();
      }
    } catch (e) {
      toast({
        title: "Qari update failed",
        description: (e as Error).message,
        variant: "destructive",
      });
    }
  };

  const copyToClipboard = (text: string, key: string, label: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    toast({
      title: "Copied!",
      description: `${label} copied to clipboard.`,
    });
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const copyEntireSeoKit = (slot: AutopilotSlot) => {
    const pkg = slot.youtubePackage;
    if (!pkg) return;
    const combined = `=== YOUTUBE VIDEO TITLE ===\n${pkg.recommendedTitle || ""}\n\n=== VIDEO DESCRIPTION (WITH TIMESTAMPS & HADITH) ===\n${pkg.description || ""}\n\n=== TAGS (<500 CHARACTERS) ===\n${pkg.tagsString || ""}`;
    copyToClipboard(combined, `all_seo_${slot.slotIndex}`, "Entire YouTube SEO Kit");
  };

  const handleDownload = (e: React.MouseEvent, url: string, filename: string) => {
    e.preventDefault();
    e.stopPropagation();
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  const handleDownloadZip = (slot: AutopilotSlot) => {
    setDownloadingZipSlot(slot.slotIndex);
    toast({
      title: "Downloading YouTube Package (.ZIP)",
      description: `Surah ${slot.surahEnglish}: Bundling 1080p Video, Master Thumbnail, and SEO text file...`,
    });

    const url = `/api/autopilot/download-package/${slot.slotIndex}`;
    const filename = `TilawahTV_Slot_${slot.slotIndex}_${slot.surahEnglish}_YouTube_Package.zip`;

    const a = document.createElement("a");
    a.href = url;
    a.setAttribute("download", filename);
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);

    setTimeout(() => {
      setDownloadingZipSlot(null);
    }, 3500);
  };

  const readySlotsCount = queue?.slots.filter((s) => s.status === "ready").length || 0;
  const overallBatchPercent = Math.round((readySlotsCount / 6) * 100);
  const isAnySlotRendering = queue?.slots.some((s) => s.status === "rendering") || batchRunning;

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <Card className="border-amber-500/30 bg-gradient-to-r from-amber-500/10 via-background to-cyan-500/10 shadow-sm">
        <CardContent className="p-6 space-y-4">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 flex-wrap">
                <Badge variant="outline" className="bg-amber-500/20 text-amber-700 dark:text-amber-300 border-amber-500/40 gap-1 text-xs font-semibold">
                  <Flame className="h-3.5 w-3.5 text-amber-500" /> Zikrullah TV Standard
                </Badge>
                <Badge variant="outline" className="bg-emerald-500/10 text-emerald-600 border-emerald-500/30 gap-1 text-xs font-semibold">
                  <ShieldCheck className="h-3 w-3" /> Multi-Qari Anti-Content-ID Active
                </Badge>
                <Badge variant="outline" className="bg-primary/10 text-primary border-primary/20 gap-1 text-xs font-mono">
                  <CalendarCheck2 className="h-3 w-3" /> Active Date: {queue?.activeDate || "2026-11-15"}
                </Badge>
                <Badge variant="outline" className="bg-primary/10 text-primary border-primary/20 gap-1 text-xs font-mono">
                  <Radio className="h-3 w-3" /> {readySlotsCount}/6 Slots Ready ({overallBatchPercent}%)
                </Badge>
              </div>
              <h2 className="text-xl md:text-2xl font-bold font-serif text-foreground">
                Daily 6-Surahs Algorithmic Autopilot
              </h2>
              <p className="text-xs md:text-sm text-muted-foreground max-w-2xl">
                Masters, synchronizes, and rotates 6 daily Quran recitation videos with 8 legendary Qaris, 1080p photographic thumbnails, and 1-Click YouTube ZIP packages.
              </p>
            </div>

            <div className="flex items-center gap-2 shrink-0 flex-wrap">
              <Button
                variant="outline"
                size="sm"
                onClick={handleAdvanceDay}
                disabled={advancingDay}
                className="h-9 gap-1.5 text-xs border-primary/40 hover:bg-primary/10 text-primary font-semibold shadow-sm"
              >
                {advancingDay ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <CalendarDays className="h-3.5 w-3.5" />}
                Advance to Next Day
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={fetchQueue}
                className="h-9 gap-1 text-xs"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Refresh
              </Button>
              <Button
                size="sm"
                onClick={handleTriggerBatch}
                disabled={isAnySlotRendering}
                className="h-9 gap-1.5 text-xs bg-amber-600 hover:bg-amber-700 text-white font-semibold shadow-md disabled:opacity-70"
              >
                {isAnySlotRendering ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Batch In Progress...
                  </>
                ) : (
                  <>
                    <Flame className="h-4 w-4 text-yellow-300" /> Render Daily 6 Batch
                  </>
                )}
              </Button>
            </div>
          </div>

          {/* Daily 6 Overall Progress Bar */}
          <div className="space-y-1.5 pt-2 border-t border-border/50">
            <div className="flex items-center justify-between text-xs text-muted-foreground font-mono">
              <span className="flex items-center gap-1.5 font-medium text-foreground">
                <Sparkles className="h-3.5 w-3.5 text-amber-500" /> Daily Broadcast Production Pipeline
              </span>
              <span className="font-semibold text-primary">{readySlotsCount} of 6 Completed ({overallBatchPercent}%)</span>
            </div>
            <Progress value={overallBatchPercent} className="h-2.5 bg-muted" />
          </div>
        </CardContent>
      </Card>

      {/* YouTube Channel Integration & Auto-Scheduler Control Center */}
      <Card className="border-red-500/30 bg-gradient-to-r from-red-500/10 via-background to-rose-500/5 shadow-sm">
        <CardContent className="p-4 md:p-5">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="flex items-center gap-3.5">
              <div className="h-10 w-10 rounded-full bg-red-600/10 border border-red-500/30 flex items-center justify-center shrink-0">
                <Youtube className="h-5 w-5 text-red-500" />
              </div>
              <div className="space-y-0.5">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-semibold text-sm text-foreground">Direct YouTube API Auto-Uploader & Scheduler</span>
                  {ytProfile?.connected ? (
                    <Badge variant="outline" className="bg-emerald-500/10 text-emerald-600 border-emerald-500/30 gap-1 text-[10px] font-semibold">
                      <CheckCircle2 className="h-3 w-3" /> Connected: {ytProfile.title}
                    </Badge>
                  ) : (
                    <Badge variant="outline" className="bg-amber-500/10 text-amber-600 border-amber-500/30 gap-1 text-[10px]">
                      Not Connected
                    </Badge>
                  )}
                  {ytProfile?.customUrl && (
                    <span className="text-[11px] font-mono text-muted-foreground">{ytProfile.customUrl}</span>
                  )}
                </div>
                <p className="text-xs text-muted-foreground">
                  {ytProfile?.connected
                    ? `Direct API active. Uploads 1080p video, 24K gold thumbnail, SEO chapters, and schedules exact release times automatically.`
                    : `Connect your channel to unlock 1-click video publishing and zero-touch daily scheduling directly from this dashboard.`}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3 shrink-0 w-full md:w-auto justify-between md:justify-end flex-wrap">
              {ytProfile?.connected ? (
                <>
                  <div className="flex items-center gap-2 pr-3 border-r border-border">
                    <Switch
                      id="auto-schedule-switch"
                      checked={!!ytProfile.autoSchedule}
                      onCheckedChange={handleToggleAutoSchedule}
                    />
                    <label htmlFor="auto-schedule-switch" className="text-xs font-medium cursor-pointer select-none">
                      Auto-Schedule on Render
                    </label>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setIsYtModalOpen(true)}
                    className="h-8 text-xs gap-1.5"
                  >
                    <Settings className="h-3.5 w-3.5" /> Channel Settings
                  </Button>
                </>
              ) : (
                <Button
                  size="sm"
                  onClick={() => setIsYtModalOpen(true)}
                  className="h-8 text-xs gap-1.5 bg-red-600 hover:bg-red-700 text-white font-semibold shadow-sm"
                >
                  <Youtube className="h-3.5 w-3.5" /> Connect YouTube Channel
                </Button>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* 6 Slots Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {queue?.slots.map((slot) => {
          const presetCfg = PRESET_LABELS[slot.preset] || PRESET_LABELS.nature_particles;
          const isRendering = slot.status === "rendering" || slotRendering === slot.slotIndex;
          const isReady = slot.status === "ready" && !!slot.videoUrl;
          const isExpanded = !!expandedSeoSlots[slot.slotIndex];
          const isQariOpen = openQariSelector === slot.slotIndex;
          const pkg = slot.youtubePackage;
          const qariName = slot.qariName || "Sheikh Mishary Rashid Alafasy";

          return (
            <Card
              key={slot.slotIndex}
              className={`flex flex-col justify-between transition-all duration-200 ${
                isReady
                  ? "border-emerald-500/40 bg-card shadow-sm"
                  : isRendering
                  ? "border-amber-500/50 bg-amber-500/5 shadow-md"
                  : "border-border bg-card"
              }`}
            >
              <CardHeader className="p-4 pb-2 space-y-2">
                <div className="flex items-center justify-between">
                  <Badge variant="outline" className="font-mono text-xs font-bold gap-1 bg-muted">
                    <Clock className="h-3 w-3 text-primary" /> {slot.time}
                  </Badge>

                  {isReady ? (
                    <Badge variant="outline" className="bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border-emerald-500/40 text-[11px] gap-1 font-semibold">
                      <CheckCircle2 className="h-3 w-3" /> Ready
                    </Badge>
                  ) : isRendering ? (
                    <Badge variant="outline" className="bg-amber-500/20 text-amber-700 dark:text-amber-300 border-amber-500/40 text-[11px] gap-1 font-semibold animate-pulse">
                      <Loader2 className="h-3 w-3 animate-spin" /> {slot.progress ? `${slot.progress}%` : "Rendering..."}
                    </Badge>
                  ) : (
                    <Badge variant="outline" className="text-muted-foreground text-[11px]">
                      Pending
                    </Badge>
                  )}
                </div>

                <div>
                  <div className="text-[11px] text-muted-foreground font-medium uppercase tracking-wider">
                    Slot {slot.slotIndex} • {slot.category}
                  </div>
                  <div className="flex items-baseline justify-between mt-1">
                    <h3 className="font-serif text-lg font-bold text-foreground">
                      Surah {slot.surahEnglish} <span className="text-xs text-muted-foreground font-mono">({slot.surahNumber})</span>
                    </h3>
                    <span className="font-arabic text-xl font-bold text-primary">
                      {slot.surahArabic}
                    </span>
                  </div>
                </div>

                {/* Qari Selector & Preset Badges */}
                <div className="pt-1 flex flex-col gap-1.5">
                  <div className="flex items-center justify-between gap-1 text-[11px]">
                    <div className="flex items-center gap-1 font-medium text-foreground">
                      <Mic className="h-3 w-3 text-amber-500 shrink-0" />
                      <span className="truncate max-w-[190px]">{qariName}</span>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setOpenQariSelector(isQariOpen ? null : slot.slotIndex)}
                      className="h-5 px-1.5 text-[10px] text-primary hover:text-primary gap-0.5"
                    >
                      <RotateCw className="h-2.5 w-2.5" /> Switch
                    </Button>
                  </div>

                  {/* Expandable Qari Selector List */}
                  {isQariOpen && (
                    <div className="p-2 rounded-lg bg-background/95 border shadow-md space-y-1 animate-in fade-in duration-150">
                      <div className="text-[10px] font-bold text-muted-foreground uppercase px-1">
                        Select Reciter for Slot {slot.slotIndex}:
                      </div>
                      <div className="grid grid-cols-1 gap-1 max-h-36 overflow-y-auto">
                        {QARI_OPTIONS.map((q) => (
                          <button
                            key={q.id}
                            onClick={() => handleSetQari(slot.slotIndex, q.id)}
                            className={`text-left text-[11px] px-2 py-1 rounded transition-colors flex items-center justify-between ${
                              slot.qari === q.id
                                ? "bg-primary/20 text-primary font-semibold"
                                : "hover:bg-muted text-foreground"
                            }`}
                          >
                            <span>{q.name}</span>
                            {slot.qari === q.id && <Check className="h-3 w-3 text-primary" />}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex items-center gap-1.5">
                    <Badge variant="outline" className={`w-fit text-[10px] font-medium ${presetCfg.color}`}>
                      {presetCfg.label}
                    </Badge>
                    <span className="text-[10px] text-muted-foreground font-mono">
                      {presetCfg.desc.split("•")[0]}
                    </span>
                  </div>
                </div>
              </CardHeader>

              <CardContent className="p-4 pt-1 space-y-3 flex-1">
                {isReady && slot.videoUrl ? (
                  <div className="space-y-3">
                    {/* Video Player */}
                    <div className="relative rounded overflow-hidden bg-black aspect-video border shadow-inner">
                      <video
                        src={slot.videoUrl}
                        controls
                        className="w-full h-full object-cover"
                      />
                    </div>

                    {/* Thumbnail Preview */}
                    {slot.thumbnailUrl && (
                      <div className="space-y-1">
                        <div className="flex items-center justify-between text-[11px] font-medium text-muted-foreground">
                          <span className="flex items-center gap-1">
                            <ImageIcon className="h-3 w-3 text-primary" /> 1080p Master Thumbnail (Zikrullah Standard)
                          </span>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={(e) => handleDownload(e, slot.thumbnailUrl!, `thumbnail_${slot.surahEnglish}.png`)}
                            className="h-5 px-1.5 text-[10px] gap-1 text-primary hover:text-primary"
                          >
                            <Download className="h-3 w-3" /> Download
                          </Button>
                        </div>
                        <div className="rounded overflow-hidden border bg-black aspect-video shadow-sm">
                          <img
                            src={slot.thumbnailUrl}
                            alt={`Thumbnail for ${slot.surahEnglish}`}
                            className="w-full h-full object-cover"
                          />
                        </div>
                      </div>
                    )}

                    {/* 1-Click Master YouTube Package ZIP Button */}
                    <Button
                      size="sm"
                      disabled={downloadingZipSlot === slot.slotIndex}
                      onClick={() => handleDownloadZip(slot)}
                      className="w-full h-8 text-[11px] gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold shadow-sm transition-all"
                    >
                      {downloadingZipSlot === slot.slotIndex ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" /> Preparing Package...
                        </>
                      ) : (
                        <>
                          <Archive className="h-3.5 w-3.5" /> Download Full YouTube Package (.ZIP)
                        </>
                      )}
                    </Button>

                    {/* Direct YouTube API Upload & Schedule Section */}
                    {slot.youtubeUpload ? (
                      <div className="p-2.5 rounded-lg bg-red-950/20 border border-red-500/30 space-y-1.5 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="flex items-center gap-1.5 font-semibold text-red-400">
                            <Youtube className="h-4 w-4 text-red-500" />
                            {slot.youtubeUpload.status === "scheduled" ? "Scheduled on YouTube" : "Uploaded to YouTube"}
                          </span>
                          <Badge variant="outline" className="text-[10px] bg-red-500/10 text-red-400 border-red-500/30 font-mono">
                            {slot.time}
                          </Badge>
                        </div>
                        <div className="text-[10px] text-muted-foreground font-mono truncate">
                          Video ID: {slot.youtubeUpload.videoId}
                        </div>
                        <div className="flex items-center gap-2 pt-1">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => window.open(slot.youtubeUpload?.studioUrl, "_blank")}
                            className="h-6 flex-1 text-[10px] gap-1 border-red-500/30 hover:bg-red-500/10 text-red-300"
                          >
                            <ExternalLink className="h-3 w-3" /> Studio
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => window.open(slot.youtubeUpload?.watchUrl, "_blank")}
                            className="h-6 flex-1 text-[10px] gap-1 text-red-400 hover:text-red-300"
                          >
                            Watch Link
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <Button
                        size="sm"
                        disabled={uploadingYtSlots[slot.slotIndex]}
                        onClick={() => handleUploadSlotToYouTube(slot)}
                        className="w-full h-8 text-[11px] gap-1.5 bg-red-600 hover:bg-red-700 text-white font-semibold shadow-sm transition-all"
                      >
                        {uploadingYtSlots[slot.slotIndex] ? (
                          <>
                            <Loader2 className="h-3.5 w-3.5 animate-spin" /> Uploading & Scheduling...
                          </>
                        ) : (
                          <>
                            <Youtube className="h-3.5 w-3.5" /> Direct Upload & Schedule ({slot.time})
                          </>
                        )}
                      </Button>
                    )}

                    {/* SEO Kit Section */}
                    {pkg && (
                      <div className="p-2.5 rounded-lg bg-muted/40 border border-border/80 space-y-2.5 text-xs">
                        {/* Recommended Title */}
                        <div className="space-y-1">
                          <div className="flex items-center justify-between text-[10px] font-bold text-primary uppercase tracking-wider">
                            <span>Recommended Title (High CTR)</span>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() =>
                                copyToClipboard(
                                  pkg.recommendedTitle || "",
                                  `title_${slot.slotIndex}`,
                                  "Recommended Title"
                                )
                              }
                              className="h-5 px-1.5 text-[10px] gap-1 font-mono"
                            >
                              {copiedKey === `title_${slot.slotIndex}` ? (
                                <Check className="h-2.5 w-2.5 text-emerald-600" />
                              ) : (
                                <Copy className="h-2.5 w-2.5" />
                              )}
                              Copy Title
                            </Button>
                          </div>
                          <div className="font-semibold text-foreground text-[11px] leading-snug line-clamp-2">
                            {pkg.recommendedTitle}
                          </div>
                        </div>

                        {/* Expandable Full SEO Drawer */}
                        <div className="pt-1">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => toggleSeoExpand(slot.slotIndex)}
                            className="w-full h-7 text-[11px] justify-between font-medium text-muted-foreground hover:text-foreground"
                          >
                            <span className="flex items-center gap-1">
                              <FileText className="h-3 w-3 text-primary" />
                              {isExpanded ? "Hide Full YouTube SEO Kit" : "View Full YouTube SEO Kit (Description & Tags)"}
                            </span>
                            {isExpanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                          </Button>
                        </div>

                        {isExpanded && (
                          <div className="pt-2 space-y-3 border-t border-border animate-in fade-in duration-200">
                            {/* Alternative Titles */}
                            {pkg.titles && pkg.titles.length > 1 && (
                              <div className="space-y-1">
                                <span className="text-[10px] font-bold text-muted-foreground uppercase">
                                  Alternative High-CTR Titles:
                                </span>
                                <div className="space-y-1">
                                  {pkg.titles.map((t, tIdx) => (
                                    <div
                                      key={tIdx}
                                      className="flex items-start justify-between gap-1 p-1.5 rounded bg-background/80 border text-[10px] font-medium"
                                    >
                                      <span className="line-clamp-2">{t}</span>
                                      <Button
                                        size="sm"
                                        variant="ghost"
                                        onClick={() => copyToClipboard(t, `alt_title_${slot.slotIndex}_${tIdx}`, `Title Option ${tIdx + 1}`)}
                                        className="h-4 px-1 text-[9px] shrink-0"
                                      >
                                        <Copy className="h-2.5 w-2.5" />
                                      </Button>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Description with Timestamps & Hadith */}
                            {pkg.description && (
                              <div className="space-y-1">
                                <div className="flex items-center justify-between text-[10px] font-bold text-muted-foreground uppercase">
                                  <span>Description (With Hadith & Timestamps)</span>
                                  <Button
                                    size="sm"
                                    variant="ghost"
                                    onClick={() => copyToClipboard(pkg.description || "", `desc_${slot.slotIndex}`, "Full Description")}
                                    className="h-5 px-1.5 text-[10px] gap-1 font-mono text-primary"
                                  >
                                    {copiedKey === `desc_${slot.slotIndex}` ? (
                                      <Check className="h-2.5 w-2.5 text-emerald-600" />
                                    ) : (
                                      <Copy className="h-2.5 w-2.5" />
                                    )}
                                    Copy Description
                                  </Button>
                                </div>
                                <Textarea
                                  readOnly
                                  value={pkg.description}
                                  className="h-36 text-[10px] font-mono leading-relaxed bg-background/90 resize-none"
                                />
                              </div>
                            )}

                            {/* Tags with Character Counter */}
                            {pkg.tagsString && (
                              <div className="space-y-1">
                                <div className="flex items-center justify-between text-[10px] font-bold text-muted-foreground uppercase">
                                  <span className="flex items-center gap-1">
                                    <Tag className="h-2.5 w-2.5 text-primary" />
                                    Tags ({pkg.tagsString.length} / 500 chars)
                                  </span>
                                  <Button
                                    size="sm"
                                    variant="ghost"
                                    onClick={() => copyToClipboard(pkg.tagsString || "", `tags_${slot.slotIndex}`, "Tags")}
                                    className="h-5 px-1.5 text-[10px] gap-1 font-mono text-primary"
                                  >
                                    {copiedKey === `tags_${slot.slotIndex}` ? (
                                      <Check className="h-2.5 w-2.5 text-emerald-600" />
                                    ) : (
                                      <Copy className="h-2.5 w-2.5" />
                                    )}
                                    Copy Tags
                                  </Button>
                                </div>
                                <Textarea
                                  readOnly
                                  value={pkg.tagsString}
                                  className="h-20 text-[10px] font-mono leading-relaxed bg-background/90 resize-none"
                                />
                              </div>
                            )}

                            {/* Master Copy Button */}
                            <Button
                              size="sm"
                              onClick={() => copyEntireSeoKit(slot)}
                              className="w-full h-7 text-[10px] gap-1.5 bg-primary/10 hover:bg-primary/20 text-primary border border-primary/30 font-semibold"
                            >
                              {copiedKey === `all_seo_${slot.slotIndex}` ? (
                                <Check className="h-3 w-3 text-emerald-600" />
                              ) : (
                                <Share2 className="h-3 w-3" />
                              )}
                              Copy Complete SEO Kit (Title + Desc + Tags)
                            </Button>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                ) : isRendering ? (
                  <div className="p-6 border border-dashed rounded-lg bg-amber-500/5 flex flex-col items-center justify-center text-center space-y-3">
                    <Loader2 className="h-8 w-8 text-amber-600 animate-spin" />
                    <div className="space-y-1">
                      <div className="text-xs font-semibold text-foreground">
                        {slot.stage || "Mastering Audio & Rendering 1080p Slides..."}
                      </div>
                      <div className="text-[10px] text-muted-foreground">
                        Applying Anti-Content-ID 4-Layer DSP & Photographic 1080p Thumbnail
                      </div>
                    </div>
                    {/* Live Progress Bar */}
                    <div className="w-full max-w-[200px] space-y-1">
                      <Progress value={slot.progress || 20} className="h-2 bg-amber-500/20" />
                      <div className="text-[10px] font-mono font-bold text-amber-700 dark:text-amber-400">
                        {slot.progress || 20}% Processed
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="p-8 border border-dashed rounded-lg bg-muted/10 flex flex-col items-center justify-center text-center space-y-2 text-muted-foreground">
                    <Video className="h-7 w-7 opacity-50" />
                    <span className="text-xs font-medium">Slot queued for broadcast</span>
                    <span className="text-[10px]">
                      Scheduled target release: {slot.targetPublishTime}
                    </span>
                  </div>
                )}
              </CardContent>

              <CardFooter className="p-3 border-t bg-muted/20 flex justify-between items-center text-xs">
                {isReady ? (
                  <div className="flex items-center justify-between w-full gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={(e) => handleDownload(e, slot.videoUrl!, `surah_${slot.surahEnglish}_1080p.mp4`)}
                      className="h-7 px-2.5 text-[11px] gap-1 font-medium"
                    >
                      <Download className="h-3 w-3" /> MP4
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => handleTriggerSlot(slot.slotIndex)}
                      className="h-7 px-2 text-[11px] gap-1 text-muted-foreground hover:text-foreground"
                    >
                      <RefreshCw className="h-3 w-3" /> Re-render
                    </Button>
                  </div>
                ) : (
                  <Button
                    size="sm"
                    onClick={() => handleTriggerSlot(slot.slotIndex)}
                    disabled={isRendering}
                    className="w-full h-8 text-xs gap-1.5 bg-primary/90 hover:bg-primary font-medium"
                  >
                    {isRendering ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
                    Render Slot {slot.slotIndex} Video
                  </Button>
                )}
              </CardFooter>
            </Card>
          );
        })}
      </div>

      {/* YouTube Channel Setup & OAuth Modal */}
      <Dialog open={isYtModalOpen} onOpenChange={setIsYtModalOpen}>
        <DialogContent className="max-w-xl bg-card border-border shadow-2xl">
          <DialogHeader>
            <div className="flex items-center gap-2 text-red-500 font-semibold">
              <Youtube className="h-5 w-5" />
              <span>YouTube Channel Integration</span>
            </div>
            <DialogTitle className="text-lg font-bold">
              {ytProfile?.connected ? "Connected YouTube Channel" : "Connect Tilawah TV Channel"}
            </DialogTitle>
            <DialogDescription className="text-xs">
              Direct YouTube Data API v3 enables 1-click video uploads, custom 1080p thumbnail attachment, and exact time-slot scheduling.
            </DialogDescription>
          </DialogHeader>

          {ytProfile?.connected ? (
            <div className="space-y-4 py-2">
              <div className="p-4 rounded-xl bg-muted/40 border border-border flex items-center gap-4">
                <Avatar className="h-14 w-14 border-2 border-red-500/40 shadow-sm">
                  <AvatarImage src={ytProfile.avatarUrl} alt={ytProfile.title} />
                  <AvatarFallback className="bg-red-600 text-white font-bold text-lg">
                    {ytProfile.title?.charAt(0) || "Y"}
                  </AvatarFallback>
                </Avatar>
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-base text-foreground">{ytProfile.title}</h3>
                    <Badge variant="outline" className="bg-emerald-500/10 text-emerald-500 border-emerald-500/30 text-[10px]">
                      Active & Verified
                    </Badge>
                  </div>
                  {ytProfile.customUrl && (
                    <div className="text-xs text-muted-foreground font-mono">{ytProfile.customUrl}</div>
                  )}
                  <div className="flex items-center gap-3 text-xs text-muted-foreground pt-0.5">
                    <span><strong>{ytProfile.subscriberCount}</strong> subscribers</span>
                    <span>•</span>
                    <span><strong>{ytProfile.videoCount}</strong> videos</span>
                  </div>
                </div>
              </div>

              <div className="p-3.5 rounded-lg bg-emerald-950/20 border border-emerald-500/30 space-y-1.5 text-xs text-emerald-400">
                <div className="font-semibold flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4" /> Ready for Zero-Touch Scheduling
                </div>
                <p className="text-[11px] text-muted-foreground">
                  Your videos will be uploaded in 1080p High Profile, with 24K gold thumbnails, SEO chapters, virtues, and scheduled for Morning, Afternoon, Evening, and Night releases automatically.
                </p>
              </div>

              <DialogFooter className="gap-2 sm:gap-0">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleOpenOAuthUrl}
                  disabled={ytAuthUrlLoading}
                  className="text-xs gap-1.5"
                >
                  {ytAuthUrlLoading ? <Loader2 className="h-3 w-3 animate-spin" /> : <RefreshCw className="h-3 w-3" />}
                  Re-authenticate / Switch Channel
                </Button>
                <Button
                  size="sm"
                  onClick={() => setIsYtModalOpen(false)}
                  className="text-xs"
                >
                  Done
                </Button>
              </DialogFooter>
            </div>
          ) : (
            <div className="space-y-4 py-2 text-xs">
              {/* Step 1: Client Secrets */}
              <div className="p-3.5 rounded-lg border border-border bg-muted/30 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-foreground flex items-center gap-1.5">
                    <Key className="h-3.5 w-3.5 text-primary" /> Step 1: Google Cloud OAuth Credentials
                  </span>
                  {ytProfile?.hasSecret && (
                    <Badge variant="outline" className="text-[10px] bg-emerald-500/10 text-emerald-500 border-emerald-500/30">
                      Credentials Saved
                    </Badge>
                  )}
                </div>
                <p className="text-[11px] text-muted-foreground">
                  Paste the contents of your <code>client_secret.json</code> from Google Cloud Console (APIs & Services &gt; Credentials &gt; OAuth 2.0 Client IDs), or enter Client ID & Secret:
                </p>

                <div className="space-y-2">
                  <Textarea
                    placeholder='Paste client_secret.json contents here... {"installed": {"client_id": "...", "client_secret": "..."}}'
                    value={ytSecretJson}
                    onChange={(e) => setYtSecretJson(e.target.value)}
                    className="font-mono text-[11px] h-20 bg-background"
                  />
                  <div className="flex items-center gap-2">
                    <Input
                      placeholder="Or Client ID (optional if JSON pasted)"
                      value={ytClientId}
                      onChange={(e) => setYtClientId(e.target.value)}
                      className="text-xs h-8"
                    />
                    <Input
                      placeholder="Client Secret"
                      type="password"
                      value={ytClientSecret}
                      onChange={(e) => setYtClientSecret(e.target.value)}
                      className="text-xs h-8"
                    />
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={ytSavingCreds || (!ytSecretJson && (!ytClientId || !ytClientSecret))}
                    onClick={handleSaveClientSecrets}
                    className="h-7 text-xs gap-1.5 w-full font-medium"
                  >
                    {ytSavingCreds ? <Loader2 className="h-3 w-3 animate-spin" /> : <Check className="h-3 w-3" />}
                    Save Client Credentials
                  </Button>
                </div>
              </div>

              {/* Step 2: Google Authorization */}
              <div className="p-3.5 rounded-lg border border-border bg-muted/30 space-y-2.5">
                <div className="font-semibold text-foreground flex items-center gap-1.5">
                  <Globe className="h-3.5 w-3.5 text-primary" /> Step 2: Authorize Your Channel
                </div>
                <p className="text-[11px] text-muted-foreground">
                  Click the button below to sign in with your Google account and grant YouTube upload permissions to Tilawah TV:
                </p>

                <Button
                  size="sm"
                  disabled={ytAuthUrlLoading || !ytProfile?.hasSecret}
                  onClick={handleOpenOAuthUrl}
                  className="w-full h-9 text-xs gap-2 bg-red-600 hover:bg-red-700 text-white font-semibold shadow-sm"
                >
                  {ytAuthUrlLoading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" /> Connecting to Google...
                    </>
                  ) : (
                    <>
                      <Youtube className="h-4 w-4" /> Authorize Tilawah TV Channel (Google OAuth)
                    </>
                  )}
                </Button>

                {/* Alternative manual code exchange */}
                <div className="pt-2 border-t border-border/60 space-y-1.5">
                  <div className="text-[11px] text-muted-foreground">
                    If Google displayed an authorization code instead of redirecting, paste it here:
                  </div>
                  <div className="flex items-center gap-2">
                    <Input
                      placeholder="Paste 4/0A... authorization code"
                      value={ytAuthCode}
                      onChange={(e) => setYtAuthCode(e.target.value)}
                      className="text-xs h-8 font-mono"
                    />
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={!ytAuthCode.trim() || ytSavingCreds}
                      onClick={handleExchangeAuthCode}
                      className="h-8 text-xs shrink-0"
                    >
                      Verify Code
                    </Button>
                  </div>
                </div>
              </div>

              <DialogFooter>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setIsYtModalOpen(false)}
                  className="text-xs"
                >
                  Close
                </Button>
              </DialogFooter>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
