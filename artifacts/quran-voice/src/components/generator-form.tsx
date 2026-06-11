import { useState, useMemo, useEffect } from "react";
import { useListSurahs, useGetSurah, getGetSurahQueryKey } from "@workspace/api-client-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Loader2, Wand2 } from "lucide-react";
import { useToast } from "@/hooks/use-toast";
import { generateArabicTts, addToHistory, type HistoryRecord } from "@/lib/hf-tts";

export function GeneratorForm({ onGenerated }: { onGenerated: (record: HistoryRecord) => void }) {
  const { toast } = useToast();
  const [mode, setMode] = useState<"surah" | "custom">("surah");
  const [selectedSurah, setSelectedSurah] = useState<string>("");
  const [startAyah, setStartAyah] = useState<string>("");
  const [endAyah, setEndAyah] = useState<string>("");
  const [customText, setCustomText] = useState("");
  const [hfToken, setHfToken] = useState(() => localStorage.getItem("hf-token") ?? "");
  const [isPending, setIsPending] = useState(false);

  const { data: surahs, isLoading: isLoadingSurahs } = useListSurahs();
  const surahNumber = selectedSurah ? parseInt(selectedSurah, 10) : 0;

  const { data: surahDetail } = useGetSurah(surahNumber, {
    query: {
      enabled: !!surahNumber,
      queryKey: getGetSurahQueryKey(surahNumber),
    },
  });

  useEffect(() => {
    if (surahDetail) {
      setStartAyah("1");
      setEndAyah(surahDetail.ayahCount.toString());
    }
  }, [surahDetail]);

  const handleTokenChange = (val: string) => {
    setHfToken(val);
    if (val.trim()) {
      localStorage.setItem("hf-token", val.trim());
    } else {
      localStorage.removeItem("hf-token");
    }
  };

  const handleGenerate = async () => {
    let textToGenerate = "";
    let title = "Custom Text";
    let surahNum: number | undefined;
    let ayahRange: string | undefined;

    if (mode === "surah") {
      if (!surahDetail) {
        toast({ title: "Error", description: "Please select a Surah first", variant: "destructive" });
        return;
      }
      const start = parseInt(startAyah, 10) || 1;
      const end = parseInt(endAyah, 10) || surahDetail.ayahCount;
      if (start > end || start < 1 || end > surahDetail.ayahCount) {
        toast({ title: "Error", description: "Invalid Ayah range", variant: "destructive" });
        return;
      }
      ayahRange = `${start}-${end}`;
      surahNum = surahNumber;
      title = `Surah ${surahDetail.englishName}, Ayah ${ayahRange}`;
      const selectedAyahs = surahDetail.ayahs.filter(
        (a) => a.numberInSurah! >= start && a.numberInSurah! <= end
      );
      textToGenerate = selectedAyahs.map((a) => a.text).join(" ");
    } else {
      if (!customText.trim()) {
        toast({ title: "Error", description: "Please enter some text", variant: "destructive" });
        return;
      }
      textToGenerate = customText.trim();
    }

    setIsPending(true);
    try {
      const { blobUrl } = await generateArabicTts({ text: textToGenerate, hfToken });

      const record: HistoryRecord = {
        id: crypto.randomUUID(),
        blobUrl,
        text: textToGenerate.length > 200 ? textToGenerate.slice(0, 200) + "…" : textToGenerate,
        surahNumber: surahNum,
        ayahRange,
        createdAt: new Date().toISOString(),
        title,
      };

      addToHistory(record);
      toast({ title: "Done!", description: "Audio generated successfully" });
      onGenerated(record);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      toast({ title: "Generation failed", description: message, variant: "destructive" });
    } finally {
      setIsPending(false);
    }
  };

  const selectedTextPreview = useMemo(() => {
    if (mode === "custom") return customText;
    if (!surahDetail) return "";
    const start = parseInt(startAyah, 10) || 1;
    const end = parseInt(endAyah, 10) || surahDetail.ayahCount;
    return surahDetail.ayahs
      .filter((a) => a.numberInSurah! >= start && a.numberInSurah! <= end)
      .map((a) => a.text)
      .join(" ");
  }, [mode, customText, surahDetail, startAyah, endAyah]);

  return (
    <div className="bg-card border rounded-2xl p-6 shadow-sm flex flex-col gap-6">
      <Tabs value={mode} onValueChange={(v) => setMode(v as "surah" | "custom")} className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="surah">Select Surah</TabsTrigger>
          <TabsTrigger value="custom">Custom Text</TabsTrigger>
        </TabsList>

        <div className="mt-6">
          <TabsContent value="surah" className="m-0 flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <Label>Surah</Label>
              <Select value={selectedSurah} onValueChange={setSelectedSurah} disabled={isLoadingSurahs}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a Surah" />
                </SelectTrigger>
                <SelectContent>
                  {surahs?.map((surah) => (
                    <SelectItem key={surah.number} value={surah.number.toString()}>
                      {surah.number}. {surah.englishName} ({surah.name})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {selectedSurah && surahDetail && (
              <div className="grid grid-cols-2 gap-4">
                <div className="flex flex-col gap-2">
                  <Label>Start Ayah (1–{surahDetail.ayahCount})</Label>
                  <Input
                    type="number"
                    min={1}
                    max={surahDetail.ayahCount}
                    value={startAyah}
                    onChange={(e) => setStartAyah(e.target.value)}
                  />
                </div>
                <div className="flex flex-col gap-2">
                  <Label>End Ayah (1–{surahDetail.ayahCount})</Label>
                  <Input
                    type="number"
                    min={1}
                    max={surahDetail.ayahCount}
                    value={endAyah}
                    onChange={(e) => setEndAyah(e.target.value)}
                  />
                </div>
              </div>
            )}
          </TabsContent>

          <TabsContent value="custom" className="m-0 flex flex-col gap-2">
            <Label>Arabic Text</Label>
            <Textarea
              dir="rtl"
              className="font-arabic text-xl leading-loose min-h-[150px] resize-y"
              placeholder="اكتب النص العربي هنا..."
              value={customText}
              onChange={(e) => setCustomText(e.target.value)}
            />
          </TabsContent>
        </div>
      </Tabs>

      {selectedTextPreview && (
        <div className="bg-muted/30 border border-muted p-4 rounded-xl max-h-[200px] overflow-y-auto">
          <p className="font-arabic text-xl leading-loose text-right text-foreground/90" dir="rtl">
            {selectedTextPreview}
          </p>
        </div>
      )}

      <div className="flex flex-col gap-2 border border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/30 rounded-xl p-4">
        <Label className="font-semibold flex items-center gap-1.5">
          Hugging Face Token <span className="text-destructive">*</span>
          <span className="text-xs font-normal text-muted-foreground">(required · free)</span>
        </Label>
        <Input
          type="text"
          placeholder="hf_xxxxxxxxxxxxxxxxxxxx"
          value={hfToken}
          onChange={(e) => handleTokenChange(e.target.value)}
          className="font-mono text-sm"
        />
        <ol className="text-xs text-muted-foreground space-y-1 list-decimal list-inside">
          <li>
            Create a free account at{" "}
            <a href="https://huggingface.co/join" target="_blank" rel="noreferrer" className="underline text-primary">
              huggingface.co/join
            </a>
          </li>
          <li>
            Open{" "}
            <a
              href="https://huggingface.co/settings/tokens/new?tokenType=read"
              target="_blank"
              rel="noreferrer"
              className="underline text-primary"
            >
              Settings → Access Tokens → New Token
            </a>{" "}
            → choose <strong>Read</strong>
          </li>
          <li>Copy the token and paste it above — it will be saved in your browser</li>
        </ol>
      </div>

      <Button
        size="lg"
        className="w-full gap-2 text-base"
        onClick={handleGenerate}
        disabled={isPending || !hfToken.trim() || (mode === "surah" && !selectedSurah) || (mode === "custom" && !customText)}
      >
        {isPending ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            Generating Audio…
          </>
        ) : (
          <>
            <Wand2 className="h-5 w-5" />
            Generate Audio
          </>
        )}
      </Button>
      <p className="text-center text-xs text-muted-foreground">
        Generated audio is AI-synthesized and copyright-free for YouTube
      </p>
    </div>
  );
}
