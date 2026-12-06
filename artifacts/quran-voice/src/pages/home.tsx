import { useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { useGetHardwareInfo } from "@workspace/api-client-react";
import { VoiceProfilesView } from "@/components/voice-profiles-view";
import { ComposeStudioView } from "@/components/compose-studio-view";
import { ProductionJobsView } from "@/components/production-jobs-view";
import { RightsLedgerView } from "@/components/rights-ledger-view";
import { ReferenceReciterView } from "@/components/reference-reciter-view";
import { AutopilotView } from "@/components/autopilot-view";
import {
  Mic,
  Sparkles,
  ListTodo,
  FileCheck2,
  Headphones,
  ShieldCheck,
  Cpu,
  Video,
  Flame,
  Youtube,
} from "lucide-react";

export default function Home() {
  const [activeTab, setActiveTab] = useState("autopilot");
  const { data: hw } = useGetHardwareInfo();

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-5xl mx-auto px-4 py-8 md:py-12 flex flex-col gap-8">
        {/* Header */}
        <header className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 text-primary/70 text-sm font-medium tracking-wide uppercase mb-1">
            <span className="font-arabic text-xl">بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ</span>
          </div>
          <h1 className="text-3xl md:text-5xl font-bold tracking-tight text-primary font-serif">
            Islamic Video Studio
          </h1>
          <p className="text-base text-muted-foreground max-w-2xl mx-auto">
            Produce original Islamic YouTube & social media videos using your authorized voice profile, rights-cleared visuals, and mandatory religious review.
          </p>

          {/* System & Hardware Capability Badges */}
          <div className="flex flex-wrap items-center justify-center gap-2 pt-2">
            <Badge variant="outline" className="gap-1 text-[11px] bg-emerald-500/10 text-emerald-600 border-emerald-500/30">
              <ShieldCheck className="h-3 w-3" /> Rights Ledger Active
            </Badge>

            <Badge variant="outline" className="gap-1 text-[11px] bg-primary/5">
              <Cpu className="h-3 w-3" />
              {hw?.device_type === "cuda" ? `GPU: ${hw.gpu_name || "CUDA"}` : "CPU Processing"}
            </Badge>

            <Badge variant="outline" className="gap-1 text-[11px] bg-primary/5">
              <Video className="h-3 w-3" />
              {hw?.ffmpeg_installed ? "FFmpeg 1080p Ready" : "FFmpeg Standby"}
            </Badge>
          </div>
        </header>

        {/* Studio Navigation Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full space-y-6">
          <div className="flex justify-center">
            <TabsList className="grid grid-cols-2 sm:grid-cols-6 h-auto p-1.5 gap-1 bg-muted/60 max-w-4xl w-full">
              <TabsTrigger value="autopilot" className="gap-1.5 py-2 text-xs font-semibold text-amber-700 dark:text-amber-300">
                <Flame className="h-3.5 w-3.5 text-amber-500" />
                <span>Daily 6 & YouTube</span>
              </TabsTrigger>
              <TabsTrigger value="voices" className="gap-1.5 py-2 text-xs">
                <Mic className="h-3.5 w-3.5" />
                <span>Voice Profiles</span>
              </TabsTrigger>
              <TabsTrigger value="compose" className="gap-1.5 py-2 text-xs">
                <Sparkles className="h-3.5 w-3.5" />
                <span>Studio & Compose</span>
              </TabsTrigger>
              <TabsTrigger value="jobs" className="gap-1.5 py-2 text-xs">
                <ListTodo className="h-3.5 w-3.5" />
                <span>Jobs & Review</span>
              </TabsTrigger>
              <TabsTrigger value="ledger" className="gap-1.5 py-2 text-xs">
                <FileCheck2 className="h-3.5 w-3.5" />
                <span>Rights Ledger</span>
              </TabsTrigger>
              <TabsTrigger value="reference" className="gap-1.5 py-2 text-xs">
                <Headphones className="h-3.5 w-3.5" />
                <span>Reference Reciters</span>
              </TabsTrigger>
            </TabsList>
          </div>

          <TabsContent value="autopilot" className="focus-visible:outline-none">
            <AutopilotView />
          </TabsContent>

          <TabsContent value="voices" className="focus-visible:outline-none">
            <VoiceProfilesView />
          </TabsContent>

          <TabsContent value="compose" className="focus-visible:outline-none">
            <ComposeStudioView onJobCreated={() => setActiveTab("jobs")} />
          </TabsContent>

          <TabsContent value="jobs" className="focus-visible:outline-none">
            <ProductionJobsView />
          </TabsContent>

          <TabsContent value="ledger" className="focus-visible:outline-none">
            <RightsLedgerView />
          </TabsContent>

          <TabsContent value="reference" className="focus-visible:outline-none">
            <ReferenceReciterView />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
