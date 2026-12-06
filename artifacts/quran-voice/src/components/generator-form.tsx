import { useState, useMemo, useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  useListSurahs,
  useGetSurah,
  useGenerateTts,
  getGetSurahQueryKey,
  getGetTtsHistoryQueryKey,
} from "@workspace/api-client-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Loader2, Mic, FileText } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

const RECITERS = [
  { id: "ar.alafasy", name: "Mishary Rashid Alafasy", arabicName: "مشاري العفاسي" },
  { id: "ar.abdulbasitmurattal", name: "Abdul Basit (Murattal)", arabicName: "عبد الباسط عبد الصمد" },
  { id: "ar.abdurrahmaansudais", name: "Abdurrahmaan As-Sudais", arabicName: "عبد الرحمن السديس" },
  { id: "ar.husary", name: "Mahmoud Khalil Al-Husary", arabicName: "محمود خليل الحصري" },
  { id: "ar.shaatree", name: "Abu Bakr Ash-Shaatree", arabicName: "أبو بكر الشاطري" },
  { id: "ar.minshawi", name: "Mohamed Seddiq El-Minshawi", arabicName: "محمد صديق المنشاوي" },
] as const;

export function GeneratorForm({
  onGenerated,
}: {
  onGenerated: (id: string, url: string, text: string, label: string) => void;
}) {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [mode, setMode] = useState<"surah" | "custom">("surah");
  const [selectedSurah, setSelectedSurah] = useState<string>("");
  const [selectedReciter, setSelectedReciter] = useState<string>(RECITERS[0].id);
  const [startAyah, setStartAyah] = useState<string>("");
  const [endAyah, setEndAyah] = useState<string>("");
  const [customText, setCustomText] = useState("");

  const { data: surahs, isLoading: isLoadingSurahs } = useListSurahs();
  const surahNumber = selectedSurah ? parseInt(selectedSurah, 10) : 0;

  const { data: surahDetail } = useGetSurah(surahNumber, {
    query: { enabled: !!surahNumber, queryKey: getGetSurahQueryKey(surahNumber) },
  });

  useEffect(() => {
    if (surahDetail) {
      setStartAyah("1");
      setEndAyah(surahDetail.ayahCount.toString());
    }
  }, [surahDetail]);

  const generateTts = useGenerateTts();

  const handleGenerate = () => {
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

      const reciterName = RECITERS.find((r) => r.id === selectedReciter)?.name ?? selectedReciter;
      const label = `Surah ${surahDetail.number} • ${surahDetail.englishName} • Ayah ${start}–${end} • ${reciterName}`;

      generateTts.mutate(
        {
          data: {
            surahNumber,
            ayahRange: `${start}-${end}`,
            reciter: selectedReciter,
            customText: null,
          },
        },
        {
          onSuccess: (result) => {
            toast({ title: "Done!", description: "Audio generated successfully" });
            queryClient.invalidateQueries({ queryKey: getGetTtsHistoryQueryKey() });
            onGenerated(result.id, result.audioUrl, result.text ?? "", label);
          },
          onError: (err) => {
            const message = (err?.data as { error?: string })?.error ?? "Generation failed. Please try again.";
            toast({ title: "Generation failed", description: message, variant: "destructive" });
          },
        }
      );
    } else {
      if (!customText.trim()) {
        toast({ title: "Error", description: "Please enter some Arabic text", variant: "destructive" });
        return;
      }
      generateTts.mutate(
        {
          data: {
            surahNumber: null,
            ayahRange: null,
            reciter: null,
            customText: customText.trim(),
          },
        },
        {
          onSuccess: (result) => {
            toast({ title: "Done!", description: "Audio generated successfully" });
            queryClient.invalidateQueries({ queryKey: getGetTtsHistoryQueryKey() });
            onGenerated(result.id, result.audioUrl, result.text ?? customText.trim(), "Custom Arabic Text");
          },
          onError: (err) => {
            const message = (err?.data as { error?: string })?.error ?? "Generation failed. Please try again.";
            toast({ title: "Generation failed", description: message, variant: "destructive" });
          },
        }
      );
    }
  };

  const ayahPreview = useMemo(() => {
    if (mode !== "surah" || !surahDetail) return null;
    const start = parseInt(startAyah, 10) || 1;
    const end = parseInt(endAyah, 10) || surahDetail.ayahCount;
    return surahDetail.ayahs
      .filter((a) => a.numberInSurah! >= start && a.numberInSurah! <= end)
      .map((a) => a.text)
      .join(" ");
  }, [mode, surahDetail, startAyah, endAyah]);

  const canGenerate =
    !generateTts.isPending &&
    (mode === "surah" ? !!selectedSurah : !!customText.trim());

  return (
    <div className="bg-card border rounded-2xl p-6 shadow-sm flex flex-col gap-6">
      <Tabs value={mode} onValueChange={(v) => setMode(v as "surah" | "custom")} className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="surah" className="gap-2">
            <Mic className="h-4 w-4" />
            Quran Recitation
          </TabsTrigger>
          <TabsTrigger value="custom" className="gap-2">
            <FileText className="h-4 w-4" />
            Custom Arabic Text
          </TabsTrigger>
        </TabsList>

        <div className="mt-6">
          <TabsContent value="surah" className="m-0 flex flex-col gap-5">
            <div className="flex flex-col gap-2">
              <Label>Reciter</Label>
              <Select value={selectedReciter} onValueChange={setSelectedReciter}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {RECITERS.map((r) => (
                    <SelectItem key={r.id} value={r.id}>
                      <span className="font-medium">{r.name}</span>
                      <span className="text-muted-foreground ml-2 font-arabic">{r.arabicName}</span>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="flex flex-col gap-2">
              <Label>Surah</Label>
              <Select value={selectedSurah} onValueChange={setSelectedSurah} disabled={isLoadingSurahs}>
                <SelectTrigger>
                  <SelectValue placeholder="Select a Surah…" />
                </SelectTrigger>
                <SelectContent className="max-h-80 overflow-y-auto">
                  {surahs?.map((surah) => (
                    <SelectItem key={surah.number} value={surah.number.toString()}>
                      <span className="font-mono text-muted-foreground text-xs mr-2">{String(surah.number).padStart(3, "0")}</span>
                      {surah.englishName}
                      <span className="font-arabic ml-2">{surah.name}</span>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {surahDetail && (
              <div className="grid grid-cols-2 gap-4">
                <div className="flex flex-col gap-2">
                  <Label>From Ayah</Label>
                  <Input
                    type="number"
                    min={1}
                    max={surahDetail.ayahCount}
                    value={startAyah}
                    onChange={(e) => setStartAyah(e.target.value)}
                  />
                </div>
                <div className="flex flex-col gap-2">
                  <Label>To Ayah (of {surahDetail.ayahCount})</Label>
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

            {ayahPreview && (
              <div className="bg-muted/30 border border-muted p-4 rounded-xl max-h-[180px] overflow-y-auto">
                <p className="font-arabic text-xl leading-loose text-right text-foreground/90" dir="rtl">
                  {ayahPreview}
                </p>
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
            <p className="text-xs text-muted-foreground">
              Custom text uses AI voice synthesis, not a real reciter.
            </p>
          </TabsContent>
        </div>
      </Tabs>

      <Button size="lg" className="w-full gap-2 text-base" onClick={handleGenerate} disabled={!canGenerate}>
        {generateTts.isPending ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" />
            {mode === "surah" ? "Fetching recitation…" : "Generating audio…"}
          </>
        ) : (
          <>
            <Mic className="h-5 w-5" />
            {mode === "surah" ? "Generate Recitation" : "Generate Audio"}
          </>
        )}
      </Button>

      <p className="text-center text-xs text-muted-foreground -mt-2">
        Recitations are sourced from free, copyright-safe audio archives
      </p>
    </div>
  );
}
