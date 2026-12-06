import { useState, useEffect, useRef } from "react";
import {
  useListVoiceProfiles,
  useCreateJob,
  useListSurahs,
  useGetSurah,
  getGetSurahQueryKey,
  getListJobsQueryKey,
} from "@workspace/api-client-react";
import { useQueryClient } from "@tanstack/react-query";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Switch } from "@/components/ui/switch";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Sparkles, Video, ShieldAlert, BookOpen, Heart, Volume2, Loader2, CheckCircle2, Copy, ExternalLink, Upload, Music } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

const STARTER_ADHAKAR = [
  {
    title: "Tasbih & Tahmid",
    type: "zikr" as const,
    text: "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ",
  },
  {
    title: "Sayyid al-Istighfar",
    type: "dua" as const,
    text: "اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ خَلَقْتَنِي وَأَنَا عَبْدُكَ وَأَنَا عَلَى عَهْدِكَ وَوَعْدِكَ مَا اسْتَطَعْتُ",
  },
  {
    title: "Salawat upon the Prophet ﷺ",
    type: "zikr" as const,
    text: "اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ وَعَلَى آلِ مُحَمَّدٍ كَمَا صَلَّيْتَ عَلَى إِبْرَاهِيمَ وَعَلَى آلِ إِبْرَاهِيمَ إِنَّكَ حَمِيدٌ مَجِيدٌ",
  },
  {
    title: "Dua for Good in Dunya & Akhirah",
    type: "dua" as const,
    text: "رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ",
  },
];

export function ComposeStudioView({ onJobCreated }: { onJobCreated?: () => void }) {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const { data: profiles } = useListVoiceProfiles();
  const { data: surahs } = useListSurahs();
  const createJob = useCreateJob();

  const [selectedProfileId, setSelectedProfileId] = useState<string>("");
  const [contentType, setContentType] = useState<"zikr" | "dua" | "quran">("zikr");
  const [title, setTitle] = useState("Tasbih & Tahmid Video");
  const [text, setText] = useState(STARTER_ADHAKAR[0].text);
  const [rightsBasis, setRightsBasis] = useState<"OWNED" | "LICENSED" | "PERMISSION_GRANTED">("OWNED");
  const [renderVideo, setRenderVideo] = useState(true);
  const [visualTemplate, setVisualTemplate] = useState("nature_particles");

  // Quran mode state
  const [selectedSurah, setSelectedSurah] = useState<string>("1");
  const [startAyah, setStartAyah] = useState("1");
  const [endAyah, setEndAyah] = useState("7");

  // Google AI Studio Qari Voice Hub State
  const [customAudioFile, setCustomAudioFile] = useState<File | null>(null);
  const [customAudioBase64, setCustomAudioBase64] = useState<string | null>(null);
  const [customAudioPreviewUrl, setCustomAudioPreviewUrl] = useState<string | null>(null);
  const [copiedPrompt, setCopiedPrompt] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const surahNumber = selectedSurah ? parseInt(selectedSurah, 10) : 1;
  const { data: surahDetail } = useGetSurah(surahNumber, {
    query: {
      enabled: contentType === "quran" && !!surahNumber,
      queryKey: getGetSurahQueryKey(surahNumber),
    },
  });

  const getAiStudioPrompt = () => {
    const bismillah = surahNumber !== 9 ? "بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ " : "";
    return `Prompt (Human-like Qari Studio Voice):
Recite in a completely human-like voice, as if a professional Qari is reciting in a studio.
The tone should be deep, calm, smooth, and spiritual.
Apply perfect Tajweed and pronunciation. Maintain natural pauses between each verse.
The voice should sound fully human, with natural intonation, slight emotion, and reverence.
Do not shorten or skip any verse.
No background music or effects, only pure, clean recitation.
Deliver in a studio-quality, clear, and crisp style suitable for listening and meditation.

${bismillah}${text}`;
  };

  const handleCopyAiPrompt = () => {
    navigator.clipboard.writeText(getAiStudioPrompt());
    setCopiedPrompt(true);
    setTimeout(() => setCopiedPrompt(false), 2500);
    toast({
      title: "Google AI Qari Prompt Copied!",
      description: "Prompt + Arabic verses copied. Paste it into Google AI Studio (generate-speech).",
    });
  };

  const handleAudioFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setCustomAudioFile(file);
    const url = URL.createObjectURL(file);
    setCustomAudioPreviewUrl(url);

    const reader = new FileReader();
    reader.onload = () => {
      setCustomAudioBase64(reader.result as string);
    };
    reader.readAsDataURL(file);
    toast({
      title: "Google AI Voice Attached!",
      description: "Audio loaded. Software will apply Anti-Content-ID Zikrullah DSP Mastering and render the video.",
    });
  };

  useEffect(() => {
    if (profiles && profiles.length > 0 && !selectedProfileId) {
      setSelectedProfileId(profiles[0].id);
    }
  }, [profiles, selectedProfileId]);

  useEffect(() => {
    if (contentType === "quran" && surahDetail) {
      setStartAyah("1");
      setEndAyah(surahDetail.ayahCount.toString());
      setTitle(`Surah ${surahDetail.englishName} (${surahDetail.number})`);
      const combinedText = surahDetail.ayahs.map((a) => a.text).join(" ۝ ");
      setText(combinedText);
    }
  }, [contentType, surahDetail]);

  const handleSelectPreset = (preset: typeof STARTER_ADHAKAR[0]) => {
    setContentType(preset.type);
    setTitle(preset.title);
    setText(preset.text);
  };

  const handleSurahAyahChange = (start: string, end: string) => {
    setStartAyah(start);
    setEndAyah(end);
    if (!surahDetail) return;
    const s = parseInt(start, 10) || 1;
    const rawE = parseInt(end, 10);
    const e = isNaN(rawE) || rawE <= 0 ? surahDetail.ayahCount : rawE;
    const filtered = surahDetail.ayahs.filter(
      (a) => (a.numberInSurah ?? 0) >= s && (a.numberInSurah ?? 0) <= e
    );
    setText(filtered.map((a) => a.text).join(" ۝ "));
  };

  const handleSubmit = () => {
    if (!selectedProfileId) {
      toast({ title: "Voice Profile Required", description: "Please create or select a voice profile first.", variant: "destructive" });
      return;
    }
    if (!text.trim()) {
      toast({ title: "Text Required", description: "Please provide the Arabic text to produce.", variant: "destructive" });
      return;
    }

    createJob.mutate(
      {
        data: {
          profileId: selectedProfileId,
          contentType,
          title: title.trim(),
          text: text.trim(),
          surahNumber: contentType === "quran" ? surahNumber : null,
          ayahStart: contentType === "quran" ? parseInt(startAyah, 10) || 1 : null,
          ayahEnd: contentType === "quran" ? Math.min(parseInt(endAyah, 10) || surahDetail?.ayahCount || 1, surahDetail?.ayahCount || 999) : null,
          edition: "tanzil-uthmani",
          rightsBasis,
          visualTemplate,
          renderVideo,
          ...((customAudioBase64 ? { customAudioBase64 } : {}) as any),
        },
      },
      {
        onSuccess: (job) => {
          toast({
            title: "Production Job Submitted",
            description: "Quran recitation audio & video generated with Tilawah TV branding.",
          });
          queryClient.invalidateQueries({ queryKey: getListJobsQueryKey() });
          onJobCreated?.();
        },
        onError: (err) => {
          toast({ title: "Submission Failed", description: (err as any)?.data?.error || "Error submitting job", variant: "destructive" });
        },
      }
    );
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-primary font-serif">Compose & Studio</h2>
        <p className="text-sm text-muted-foreground">
          Synthesize original Islamic spoken audio and assemble rights-cleared videos using your authorized voice profile.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-6">
          <Card className="border shadow-sm">
            <CardHeader className="pb-4">
              <CardTitle className="text-lg font-serif">1. Voice Profile & Content Type</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Select Authorized Voice Profile</Label>
                {profiles && profiles.length > 0 ? (
                  <Select value={selectedProfileId} onValueChange={setSelectedProfileId}>
                    <SelectTrigger>
                      <SelectValue placeholder="Choose a voice profile" />
                    </SelectTrigger>
                    <SelectContent>
                      {profiles.map((p) => (
                        <SelectItem key={p.id} value={p.id}>
                          {p.name} ({p.engine})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                ) : (
                  <div className="p-3 bg-muted rounded text-xs text-muted-foreground flex items-center justify-between">
                    <span>No voice profile available. Please create one in Voice Profiles.</span>
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <Label>Content Category</Label>
                <div className="grid grid-cols-3 gap-3">
                  <Button
                    type="button"
                    variant={contentType === "zikr" ? "default" : "outline"}
                    className="gap-2 h-14 flex-col justify-center"
                    onClick={() => {
                      setContentType("zikr");
                      setTitle("Zikrullah Remembrance");
                      setText(STARTER_ADHAKAR[0].text);
                    }}
                  >
                    <Heart className="h-4 w-4" />
                    <span className="text-xs">Zikr (Adhkar)</span>
                  </Button>
                  <Button
                    type="button"
                    variant={contentType === "dua" ? "default" : "outline"}
                    className="gap-2 h-14 flex-col justify-center"
                    onClick={() => {
                      setContentType("dua");
                      setTitle("Daily Dua Supplication");
                      setText(STARTER_ADHAKAR[1].text);
                    }}
                  >
                    <Volume2 className="h-4 w-4" />
                    <span className="text-xs">Dua (Supplication)</span>
                  </Button>
                  <Button
                    type="button"
                    variant={contentType === "quran" ? "default" : "outline"}
                    className="gap-2 h-14 flex-col justify-center"
                    onClick={() => setContentType("quran")}
                  >
                    <BookOpen className="h-4 w-4" />
                    <span className="text-xs">Quran Recitation</span>
                  </Button>
                </div>
              </div>

              {contentType === "quran" ? (
                <div className="p-4 bg-muted/30 border border-muted rounded-xl space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-primary uppercase tracking-wider">Quran Text Authority</span>
                    <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded font-mono">Tanzil Uthmani Text</span>
                  </div>

                  <div className="grid grid-cols-3 gap-3">
                    <div className="space-y-1">
                      <Label className="text-xs">Surah</Label>
                      <Select value={selectedSurah} onValueChange={(val) => {
                        setSelectedSurah(val);
                      }}>
                        <SelectTrigger className="text-xs">
                          <SelectValue placeholder="Surah" />
                        </SelectTrigger>
                        <SelectContent className="max-h-80 overflow-y-auto">
                          {surahs?.map((s) => (
                            <SelectItem key={s.number} value={s.number.toString()}>
                              {s.number}. {s.englishName} ({s.arabicName})
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="space-y-1">
                      <Label className="text-xs">Start Ayah</Label>
                      <Input
                        type="number"
                        min={1}
                        max={surahDetail?.ayahCount ?? 1}
                        value={startAyah}
                        onChange={(e) => handleSurahAyahChange(e.target.value, endAyah)}
                        className="text-xs"
                      />
                    </div>

                    <div className="space-y-1">
                      <div className="flex items-center justify-between">
                        <Label className="text-xs">End Ayah</Label>
                        {surahDetail && (
                          <span className="text-[10px] text-muted-foreground font-mono">
                            Max: {surahDetail.ayahCount}
                          </span>
                        )}
                      </div>
                      <Input
                        type="number"
                        min={1}
                        max={surahDetail?.ayahCount ?? 1}
                        value={endAyah}
                        onChange={(e) => handleSurahAyahChange(startAyah, e.target.value)}
                        className="text-xs"
                      />
                    </div>
                  </div>

                  <Alert className="bg-amber-500/10 border-amber-500/30 text-amber-900 dark:text-amber-200 py-2">
                    <ShieldAlert className="h-4 w-4 text-amber-600" />
                    <AlertTitle className="text-xs font-semibold">Mandatory Tajweed Gate</AlertTitle>
                    <AlertDescription className="text-xs">
                      Generated Quran audio will be held in review status until checked and approved by a qualified reviewer.
                    </AlertDescription>
                  </Alert>

                  {/* Google AI Studio Qari Hub */}
                  <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Sparkles className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                        <span className="text-xs font-bold text-emerald-800 dark:text-emerald-300">
                          Google AI Studio Qari Generator (Zero Content-ID Safe)
                        </span>
                      </div>
                      <span className="text-[10px] bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 px-2 py-0.5 rounded font-mono font-bold">
                        Gemini 3.8 Flash TTS • Fola
                      </span>
                    </div>

                    <p className="text-xs text-muted-foreground leading-relaxed">
                      Generate 100% unique human-like Qari recitation with perfect Tajweed. Our software will apply the <strong>Zikrullah TV Sanctuary DSP Master Chain</strong> to ensure crystal-clear studio resonance with 0% Content ID risk.
                    </p>

                    <div className="flex items-center gap-2 pt-1">
                      <Button
                        type="button"
                        size="sm"
                        variant={copiedPrompt ? "default" : "secondary"}
                        className="h-8 text-xs gap-1.5 flex-1"
                        onClick={handleCopyAiPrompt}
                      >
                        {copiedPrompt ? (
                          <>
                            <CheckCircle2 className="h-3.5 w-3.5 text-white" />
                            Prompt & Verses Copied!
                          </>
                        ) : (
                          <>
                            <Copy className="h-3.5 w-3.5" />
                            Copy AI Studio Prompt + Verses
                          </>
                        )}
                      </Button>

                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        className="h-8 text-xs gap-1.5"
                        onClick={() => window.open("https://aistudio.google.com/generate-speech", "_blank")}
                      >
                        <ExternalLink className="h-3.5 w-3.5 text-emerald-600" />
                        Open AI Studio
                      </Button>
                    </div>

                    {/* Custom Audio Upload */}
                    <div className="pt-2 border-t border-emerald-500/20 space-y-2">
                      <div className="flex items-center justify-between">
                        <Label className="text-xs font-semibold">Attach Generated Qari Audio:</Label>
                        {customAudioFile && (
                          <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-mono">
                            ✓ {customAudioFile.name} ({(customAudioFile.size / 1024).toFixed(0)} KB)
                          </span>
                        )}
                      </div>

                      <div className="flex items-center gap-2">
                        <input
                          ref={fileInputRef}
                          type="file"
                          accept="audio/*,.wav,.mp3"
                          className="hidden"
                          onChange={handleAudioFileUpload}
                        />
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          className="h-8 text-xs gap-1.5 flex-1 border-dashed border-emerald-500/40 hover:bg-emerald-500/10"
                          onClick={() => fileInputRef.current?.click()}
                        >
                          <Upload className="h-3.5 w-3.5 text-emerald-600" />
                          {customAudioFile ? "Change Attached Audio" : "Upload Generated Audio (.wav / .mp3)"}
                        </Button>
                      </div>

                      {customAudioPreviewUrl && (
                        <div className="p-2 bg-background/80 rounded-lg border flex items-center gap-3">
                          <Music className="h-4 w-4 text-emerald-600 flex-shrink-0" />
                          <audio controls src={customAudioPreviewUrl} className="h-7 w-full" />
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label className="text-xs text-muted-foreground">Or Pick a Curated Preset:</Label>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {STARTER_ADHAKAR.map((item, i) => (
                      <Button
                        key={i}
                        type="button"
                        variant="ghost"
                        size="sm"
                        className="h-7 text-xs bg-muted/50 hover:bg-muted"
                        onClick={() => handleSelectPreset(item)}
                      >
                        {item.title}
                      </Button>
                    ))}
                  </div>
                </div>
              )}

              <div className="space-y-2">
                <Label htmlFor="title">Project / Video Title</Label>
                <Input
                  id="title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. SubhanAllah Adhkar Remembrance"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="text">Arabic Script</Label>
                <Textarea
                  id="text"
                  dir="rtl"
                  rows={4}
                  className="font-arabic text-xl text-right leading-loose"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          <Card className="border shadow-sm">
            <CardHeader className="pb-3">
              <CardTitle className="text-lg font-serif">2. Media Assembly & Rights Basis</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between p-3 bg-muted/30 rounded-lg">
                <div className="space-y-0.5">
                  <Label className="font-medium text-sm flex items-center gap-2">
                    <Video className="h-4 w-4 text-primary" /> Render 1080p Video via FFmpeg
                  </Label>
                  <p className="text-xs text-muted-foreground">
                    Assembles audio with animated background graphics and typographic title.
                  </p>
                </div>
                <Switch checked={renderVideo} onCheckedChange={setRenderVideo} />
              </div>

              {renderVideo && (
                <div className="space-y-2">
                  <Label className="text-xs">Visual Template</Label>
                  <Select value={visualTemplate} onValueChange={setVisualTemplate}>
                    <SelectTrigger className="text-xs">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="nature_particles">Nature Particles & Dark Midnight Blue</SelectItem>
                      <SelectItem value="islamic_geometry">Islamic Arabesque Emerald Green</SelectItem>
                      <SelectItem value="abstract_calm">Abstract Calm Deep Indigo</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              )}

              <div className="space-y-2">
                <Label className="text-xs">Rights Ownership Basis</Label>
                <RadioGroup
                  value={rightsBasis}
                  onValueChange={(val: any) => setRightsBasis(val)}
                  className="grid grid-cols-3 gap-2"
                >
                  <div className="flex items-center space-x-2 border p-2.5 rounded-lg text-xs">
                    <RadioGroupItem value="OWNED" id="r_owned" />
                    <Label htmlFor="r_owned" className="cursor-pointer text-xs">100% Owned</Label>
                  </div>
                  <div className="flex items-center space-x-2 border p-2.5 rounded-lg text-xs">
                    <RadioGroupItem value="LICENSED" id="r_licensed" />
                    <Label htmlFor="r_licensed" className="cursor-pointer text-xs">Licensed Asset</Label>
                  </div>
                  <div className="flex items-center space-x-2 border p-2.5 rounded-lg text-xs">
                    <RadioGroupItem value="PERMISSION_GRANTED" id="r_perm" />
                    <Label htmlFor="r_perm" className="cursor-pointer text-xs">Permission Granted</Label>
                  </div>
                </RadioGroup>
              </div>
            </CardContent>
            <CardFooter className="pt-2 border-t flex justify-end">
              <Button onClick={handleSubmit} disabled={createJob.isPending || !selectedProfileId} className="gap-2">
                {createJob.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                Generate & Assemble Production
              </Button>
            </CardFooter>
          </Card>
        </div>

        {/* Sidebar Summary */}
        <div className="space-y-4">
          <Card className="border shadow-sm">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-primary">
                <CheckCircle2 className="h-4 w-4" /> Production Compliance Checklist
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs text-muted-foreground">
              <div className="flex items-start gap-2">
                <span className="text-emerald-500 font-bold">✓</span>
                <span><strong>Zero-Piracy:</strong> No third-party recitation audio is converted or used without license.</span>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-emerald-500 font-bold">✓</span>
                <span><strong>Voice Authorization:</strong> Using registered voice profile with legal consent timestamp.</span>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-emerald-500 font-bold">✓</span>
                <span><strong>Rights Ledger:</strong> Automatic record created with cryptographic tracking ID.</span>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-amber-500 font-bold">!</span>
                <span><strong>Quran Policy:</strong> Quran jobs enter a mandatory religious review gate before video export.</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
