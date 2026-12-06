import { useState, useEffect } from "react";
import {
  useListJobs,
  useReviewJob,
  getListJobsQueryKey,
} from "@workspace/api-client-react";
import { useQueryClient } from "@tanstack/react-query";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import {
  Play,
  Video,
  Download,
  ShieldAlert,
  CheckCircle2,
  XCircle,
  Clock,
  UserCheck,
  FileText,
  Loader2,
  Image,
  Copy,
  Sparkles,
  Check,
} from "lucide-react";
import { useToast } from "@/hooks/use-toast";

const TAJWEED_CHECKS = [
  "Accurate Harakat (vowels & diacritics) verified against Tanzil Uthmani",
  "Makharij (letter articulation points) correct without distortion",
  "Madd (elongation) and Ghunna (nasalization) rules observed",
  "Appropriate Waqf (stopping points) and verse continuity",
];

interface YoutubePackage {
  jobId: string;
  surahNumber: number;
  surahArabic: string;
  surahEnglish: string;
  titles: string[];
  recommendedTitle: string;
  tags: string[];
  tagsString: string;
  description: string;
  thumbnailUrl: string;
}

function JobYoutubeKit({ jobId, jobTitle }: { jobId: string; jobTitle: string }) {
  const { toast } = useToast();
  const [pkg, setPkg] = useState<YoutubePackage | null>(null);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const fetchPackage = async () => {
    try {
      setLoading(true);
      const res = await fetch(`/api/jobs/${jobId}/youtube-package`);
      if (res.ok) {
        const data = await res.json();
        setPkg(data);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPackage();
  }, [jobId]);

  const handleGenerate = async () => {
    try {
      setGenerating(true);
      const res = await fetch(`/api/jobs/${jobId}/youtube-package`, { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setPkg(data);
        toast({
          title: "YouTube Kit & Thumbnail Generated!",
          description: "Claude-YouTube SEO metadata and 1080p photographic thumbnail ready.",
        });
      } else {
        toast({
          title: "Generation failed",
          description: "Could not generate YouTube package.",
          variant: "destructive",
        });
      }
    } catch (e) {
      toast({
        title: "Error",
        description: (e as Error).message,
        variant: "destructive",
      });
    } finally {
      setGenerating(false);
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

  const copyAll = () => {
    if (!pkg) return;
    const combined = `=== RECOMMENDED TITLE ===\n${pkg.recommendedTitle}\n\n=== ALTERNATIVE TITLES ===\n${pkg.titles.join("\n")}\n\n=== DESCRIPTION ===\n${pkg.description}\n\n=== TAGS ===\n${pkg.tagsString}`;
    copyToClipboard(combined, "all", "Entire Claude-YouTube SEO Kit");
  };

  if (loading) {
    return (
      <div className="p-4 border rounded-lg bg-muted/20 flex items-center justify-center gap-2 text-xs text-muted-foreground">
        <Loader2 className="h-4 w-4 animate-spin text-primary" /> Loading YouTube SEO & Thumbnail...
      </div>
    );
  }

  if (!pkg) {
    return (
      <div className="p-3 border border-dashed rounded-lg bg-muted/10 flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Sparkles className="h-4 w-4 text-amber-500" />
          <span>YouTube SEO & 1080p Thumbnail Kit not generated yet.</span>
        </div>
        <Button
          size="sm"
          variant="outline"
          onClick={handleGenerate}
          disabled={generating}
          className="h-7 text-xs gap-1.5"
        >
          {generating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5 text-primary" />}
          Generate YouTube Kit
        </Button>
      </div>
    );
  }

  return (
    <div className="mt-4 pt-3 border-t space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="bg-red-500/10 text-red-600 border-red-500/30 gap-1 text-[11px] font-semibold">
            <Video className="h-3 w-3" /> YouTube SEO & 1080p Thumbnail Kit
          </Badge>
          <span className="text-[11px] text-muted-foreground font-mono">Claude-YouTube Framework</span>
        </div>
        <div className="flex gap-1.5">
          <Button
            size="sm"
            variant="outline"
            onClick={handleGenerate}
            disabled={generating}
            className="h-6 text-[11px] px-2 gap-1 text-muted-foreground hover:text-foreground"
          >
            {generating ? <Loader2 className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
            Regenerate
          </Button>
          <Button
            size="sm"
            onClick={copyAll}
            className="h-6 text-[11px] px-2.5 gap-1 bg-emerald-600 hover:bg-emerald-700 text-white"
          >
            {copiedKey === "all" ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
            Copy Entire SEO Kit
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {/* 1080p Thumbnail Preview */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="flex items-center gap-1 text-muted-foreground">
              <Image className="h-3.5 w-3.5 text-primary" /> 1080p Master Thumbnail
            </span>
            <a
              href={`${pkg.thumbnailUrl}?v=${Date.now()}`}
              download={`thumbnail_${pkg.surahEnglish || jobId}.png`}
              target="_blank"
              rel="noreferrer"
            >
              <Button size="sm" variant="ghost" className="h-5 px-1.5 text-[10px] gap-1 text-primary">
                <Download className="h-3 w-3" /> Download
              </Button>
            </a>
          </div>
          <div className="relative group rounded-md overflow-hidden border bg-black shadow-sm aspect-video">
            <img
              src={`${pkg.thumbnailUrl}?v=${Date.now()}`}
              alt={`Thumbnail for ${jobTitle}`}
              className="w-full h-full object-cover transition-transform group-hover:scale-105 duration-300"
            />
            <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
              <a
                href={`${pkg.thumbnailUrl}?v=${Date.now()}`}
                download={`thumbnail_${pkg.surahEnglish || jobId}.png`}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-primary text-primary-foreground text-xs font-semibold rounded shadow-md"
              >
                <Download className="h-3.5 w-3.5" /> Download Full 1080p
              </a>
            </div>
          </div>
        </div>

        {/* Title Variants */}
        <div className="md:col-span-2 space-y-2">
          <div className="flex items-center justify-between text-xs font-medium">
            <span className="text-muted-foreground">Claude-YouTube Title Matrix (Pick for CTR)</span>
          </div>
          <div className="space-y-1.5">
            {pkg.titles.map((titleStr, idx) => {
              const label = idx === 0 ? "Hybrid / Recommended" : idx === 1 ? "Search Intent" : "Browse / Emotional";
              const isRecommended = idx === 0;
              return (
                <div
                  key={idx}
                  className={`p-2 rounded border text-xs flex items-center justify-between gap-2 ${
                    isRecommended ? "bg-primary/5 border-primary/30" : "bg-muted/30"
                  }`}
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-1.5 mb-0.5">
                      <span className={`text-[10px] font-semibold px-1 rounded ${
                        isRecommended ? "bg-primary/20 text-primary" : "bg-muted text-muted-foreground"
                      }`}>
                        {label}
                      </span>
                    </div>
                    <div className="font-medium text-foreground truncate">{titleStr}</div>
                  </div>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => copyToClipboard(titleStr, `title_${idx}`, label)}
                    className="h-6 px-2 text-[11px] shrink-0 gap-1"
                  >
                    {copiedKey === `title_${idx}` ? (
                      <Check className="h-3 w-3 text-emerald-600" />
                    ) : (
                      <Copy className="h-3 w-3" />
                    )}
                    Copy
                  </Button>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Description & Tags Accordion / Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
        {/* Description */}
        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-muted-foreground">
              Description (Hook + Chapters + Hadith)
            </span>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => copyToClipboard(pkg.description, "desc", "Description")}
              className="h-5 px-1.5 text-[11px] gap-1 text-primary"
            >
              {copiedKey === "desc" ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
              Copy
            </Button>
          </div>
          <Textarea
            readOnly
            value={pkg.description}
            rows={5}
            className="text-[11px] font-mono leading-relaxed resize-none bg-muted/20"
          />
        </div>

        {/* Tags */}
        <div className="space-y-1">
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-muted-foreground">
              Tags ({pkg.tags.length} tags • {pkg.tagsString.length}/500 chars)
            </span>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => copyToClipboard(pkg.tagsString, "tags", "Tags")}
              className="h-5 px-1.5 text-[11px] gap-1 text-primary"
            >
              {copiedKey === "tags" ? <Check className="h-3 w-3 text-emerald-600" /> : <Copy className="h-3 w-3" />}
              Copy
            </Button>
          </div>
          <Textarea
            readOnly
            value={pkg.tagsString}
            rows={5}
            className="text-[11px] font-mono leading-relaxed resize-none bg-muted/20"
          />
        </div>
      </div>
    </div>
  );
}

export function ProductionJobsView() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const { data: jobs, isLoading } = useListJobs();
  const reviewJob = useReviewJob();

  const [reviewDialogOpen, setReviewDialogOpen] = useState(false);
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [reviewerName, setReviewerName] = useState("");
  const [selectedChecks, setSelectedChecks] = useState<string[]>(TAJWEED_CHECKS);
  const [reviewNotes, setReviewNotes] = useState("");

  const handleOpenReview = (jobId: string) => {
    setSelectedJobId(jobId);
    setReviewerName("");
    setSelectedChecks(TAJWEED_CHECKS);
    setReviewNotes("");
    setReviewDialogOpen(true);
  };

  const handleCheckToggle = (check: string) => {
    setSelectedChecks((prev) =>
      prev.includes(check) ? prev.filter((c) => c !== check) : [...prev, check]
    );
  };

  const handleReviewSubmit = (action: "approve" | "reject") => {
    if (!selectedJobId) return;
    if (!reviewerName.trim()) {
      toast({ title: "Reviewer Name Required", description: "Please enter the reviewer's name or qualified role.", variant: "destructive" });
      return;
    }

    reviewJob.mutate(
      {
        id: selectedJobId,
        data: {
          action,
          reviewerName: reviewerName.trim(),
          tajweedChecklist: selectedChecks,
          notes: reviewNotes.trim(),
        },
      },
      {
        onSuccess: (job) => {
          toast({
            title: action === "approve" ? "Recitation Approved" : "Recitation Rejected",
            description: action === "approve" ? "Video rendering triggered and ledger updated." : "Job marked as failed.",
          });
          queryClient.invalidateQueries({ queryKey: getListJobsQueryKey() });
          setReviewDialogOpen(false);
        },
        onError: (err) => {
          toast({ title: "Review Failed", description: (err as any)?.data?.error || "Error recording review", variant: "destructive" });
        },
      }
    );
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-primary font-serif">Production Jobs & Review Gate</h2>
        <p className="text-sm text-muted-foreground">
          Monitor audio synthesis, inspect output quality, enforce Tajweed human approvals, and preview rendered videos.
        </p>
      </div>

      {isLoading ? (
        <div className="flex justify-center p-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      ) : jobs && jobs.length > 0 ? (
        <div className="space-y-4">
          {jobs.map((job) => (
            <Card key={job.id} className="border shadow-sm overflow-hidden">
              <CardHeader className="pb-3 bg-muted/20 border-b">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <CardTitle className="text-base font-serif">{job.title}</CardTitle>
                      <Badge variant="outline" className="text-[11px] capitalize">
                        {job.contentType}
                      </Badge>
                    </div>
                    <CardDescription className="text-xs">
                      ID: {job.id} • Profile: {job.profileName || job.profileId} • {new Date(job.createdAt).toLocaleString()}
                    </CardDescription>
                  </div>

                  <div className="flex items-center gap-2">
                    {job.reviewState === "pending" && (
                      <Badge className="bg-amber-500/10 text-amber-600 border-amber-500/30 gap-1" variant="outline">
                        <Clock className="h-3 w-3" /> Needs Tajweed Review
                      </Badge>
                    )}
                    {job.reviewState === "approved" && (
                      <Badge className="bg-emerald-500/10 text-emerald-600 border-emerald-500/30 gap-1" variant="outline">
                        <CheckCircle2 className="h-3 w-3" /> Tajweed Approved
                      </Badge>
                    )}
                    {job.reviewState === "rejected" && (
                      <Badge variant="destructive" className="gap-1">
                        <XCircle className="h-3 w-3" /> Rejected
                      </Badge>
                    )}
                    {job.reviewState === "not_required" && (
                      <Badge variant="secondary" className="text-xs">Original Spoken</Badge>
                    )}
                  </div>
                </div>
              </CardHeader>

              <CardContent className="space-y-4 pt-4 pb-3">
                <div className="p-3 bg-muted/20 border rounded-lg text-right font-arabic text-lg leading-loose" dir="rtl">
                  {job.text}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {/* Audio Player */}
                  {job.audioUrl && (
                    <div className="p-3 bg-muted/40 rounded-lg space-y-1">
                      <span className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                        <Play className="h-3 w-3" /> Recitation Audio
                      </span>
                      <audio src={`${job.audioUrl}?v=${job.createdAt || Date.now()}&refresh=true`} controls preload="metadata" className="w-full h-8" />
                    </div>
                  )}

                  {/* Video Player */}
                  {job.videoUrl ? (
                    <div className="p-3 bg-muted/40 rounded-lg space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                          <Video className="h-3 w-3" /> Rendered 1080p Video
                        </span>
                        <a href={`${job.videoUrl}?v=${job.createdAt || Date.now()}&refresh=true`} download={`${job.id}.mp4`}>
                          <Button size="sm" variant="outline" className="h-6 text-[11px] gap-1">
                            <Download className="h-3 w-3" /> Download MP4
                          </Button>
                        </a>
                      </div>
                      <video src={`${job.videoUrl}?v=${job.createdAt || Date.now()}&refresh=true`} controls className="w-full max-h-48 rounded bg-black" />
                    </div>
                  ) : job.reviewState === "pending" ? (
                    <div className="p-3 border border-amber-500/20 bg-amber-500/5 rounded-lg flex flex-col justify-center items-center text-center space-y-2">
                      <ShieldAlert className="h-6 w-6 text-amber-600" />
                      <span className="text-xs font-medium text-amber-800 dark:text-amber-300">
                        Video rendering paused awaiting religious review.
                      </span>
                      <Button size="sm" onClick={() => handleOpenReview(job.id)} className="h-7 text-xs gap-1">
                        <UserCheck className="h-3.5 w-3.5" /> Open Review Gate
                      </Button>
                    </div>
                  ) : null}

                  {/* YouTube Thumbnail & SEO Automation Kit */}
                  {job.videoUrl && <JobYoutubeKit jobId={job.id} jobTitle={job.title} />}
                </div>

                {job.reviewNotes && (
                  <div className="text-xs p-2 bg-muted/50 rounded text-muted-foreground">
                    <strong>Review Log:</strong> {job.reviewNotes}
                  </div>
                )}
              </CardContent>

              <CardFooter className="pt-2 pb-3 border-t bg-muted/10 flex justify-between items-center text-xs text-muted-foreground">
                <span className="font-mono text-[11px]">Ledger Receipt: {job.rightsLedgerId || "Stamping..."}</span>
                {job.reviewState === "pending" && (
                  <Button size="sm" variant="outline" onClick={() => handleOpenReview(job.id)} className="gap-1.5 h-7">
                    <UserCheck className="h-3.5 w-3.5 text-primary" /> Review Recitation
                  </Button>
                )}
              </CardFooter>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-12 text-center border-dashed">
          <div className="max-w-md mx-auto space-y-3">
            <div className="h-12 w-12 rounded-full bg-primary/10 flex items-center justify-center mx-auto text-primary">
              <FileText className="h-6 w-6" />
            </div>
            <h3 className="font-serif text-lg font-bold">No Production Jobs</h3>
            <p className="text-sm text-muted-foreground">
              Submit your first original Zikr, Dua, or Quran recitation job in the Studio tab.
            </p>
          </div>
        </Card>
      )}

      {/* Tajweed Review Dialog */}
      <Dialog open={reviewDialogOpen} onOpenChange={setReviewDialogOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="font-serif text-xl flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-amber-600" /> Quran Religious Review Gate
            </DialogTitle>
            <DialogDescription>
              Audio must be verified by a human qualified in Quranic recitation before video export.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-2">
            <div className="space-y-2">
              <Label>Tajweed & Recitation Quality Checklist</Label>
              <div className="space-y-2">
                {TAJWEED_CHECKS.map((check, idx) => (
                  <div key={idx} className="flex items-start space-x-2">
                    <Checkbox
                      id={`chk_${idx}`}
                      checked={selectedChecks.includes(check)}
                      onCheckedChange={() => handleCheckToggle(check)}
                    />
                    <Label htmlFor={`chk_${idx}`} className="text-xs leading-normal cursor-pointer">
                      {check}
                    </Label>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="revName">Reviewer Name & Role</Label>
              <Input
                id="revName"
                placeholder="e.g. Qari Ahmad / Studio Sound Lead"
                value={reviewerName}
                onChange={(e) => setReviewerName(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="revNotes">Observations or Notes</Label>
              <Textarea
                id="revNotes"
                placeholder="All letters and harakat accurately pronounced without hesitation..."
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
                rows={2}
              />
            </div>
          </div>

          <div className="flex justify-between items-center pt-2 border-t">
            <Button
              variant="destructive"
              onClick={() => handleReviewSubmit("reject")}
              disabled={reviewJob.isPending}
            >
              Reject Recitation
            </Button>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setReviewDialogOpen(false)}>
                Cancel
              </Button>
              <Button
                onClick={() => handleReviewSubmit("approve")}
                disabled={reviewJob.isPending || selectedChecks.length < 3}
                className="gap-1 bg-emerald-600 hover:bg-emerald-700"
              >
                {reviewJob.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Approve & Render Video
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
