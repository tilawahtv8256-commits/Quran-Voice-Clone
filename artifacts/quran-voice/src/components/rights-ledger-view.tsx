import { useGetLedger } from "@workspace/api-client-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ShieldCheck, FileCheck, CheckCircle2, Lock, AlertTriangle, Loader2 } from "lucide-react";

export function RightsLedgerView() {
  const { data: entries, isLoading } = useGetLedger();

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-primary font-serif">Rights & Compliance Ledger</h2>
        <p className="text-sm text-muted-foreground">
          Auditable, immutable registry guaranteeing copyright safety and religious compliance for all exported media.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="bg-emerald-500/5 border-emerald-500/20">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-emerald-700 dark:text-emerald-400">
              <ShieldCheck className="h-4 w-4" /> Zero Third-Party Swapping
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Strict policy prevents downloading arbitrary third-party recitations to bypass YouTube Content ID.
          </CardContent>
        </Card>

        <Card className="bg-blue-500/5 border-blue-500/20">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-blue-700 dark:text-blue-400">
              <FileCheck className="h-4 w-4" /> Verified Text Sources
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Quranic Arabic is pulled exclusively from Tanzil Uthmani authorities—never guessed by speech recognition.
          </CardContent>
        </Card>

        <Card className="bg-amber-500/5 border-amber-500/20">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-semibold flex items-center gap-1.5 text-amber-700 dark:text-amber-400">
              <AlertTriangle className="h-4 w-4" /> Pretrained Weight Licensing
            </CardTitle>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Model weights under CC-BY-NC are clearly flagged to prevent unauthorized commercial monetization claims.
          </CardContent>
        </Card>
      </div>

      {isLoading ? (
        <div className="flex justify-center p-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      ) : entries && entries.length > 0 ? (
        <div className="space-y-3">
          {entries.map((entry) => (
            <Card key={entry.id} className="border shadow-sm">
              <CardContent className="p-4 space-y-2">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b pb-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-primary">{entry.id}</span>
                    <Badge variant="outline" className="text-[11px] bg-primary/5">
                      {entry.exportType}
                    </Badge>
                    <Badge className="bg-emerald-500/10 text-emerald-600 border-emerald-500/30 text-[11px]">
                      {entry.rightsBasis}
                    </Badge>
                  </div>
                  <span className="text-xs text-muted-foreground font-mono">
                    {new Date(entry.timestamp).toLocaleString()}
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs pt-1">
                  <div>
                    <span className="text-muted-foreground">Voice Profile: </span>
                    <strong className="text-foreground">{entry.voiceProfileName || entry.voiceProfileId}</strong>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Text Authority: </span>
                    <strong className="text-foreground">{entry.textSource}</strong>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Synthesis Engine: </span>
                    <span className="font-mono">{entry.engineName}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">Tajweed Approval: </span>
                    {entry.tajweedApproved ? (
                      <span className="text-emerald-600 font-semibold inline-flex items-center gap-1">
                        <CheckCircle2 className="h-3 w-3" /> Approved {entry.reviewerName ? `(${entry.reviewerName})` : ""}
                      </span>
                    ) : (
                      <span className="text-amber-600 font-semibold">Pending / Not Required</span>
                    )}
                  </div>
                </div>

                <div className="p-2 bg-muted/40 rounded text-[11px] text-muted-foreground flex items-center gap-2 mt-2">
                  <Lock className="h-3.5 w-3.5 text-primary flex-shrink-0" />
                  <span><strong>Compliance Assertion:</strong> {entry.complianceAssertion}</span>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-12 text-center border-dashed">
          <div className="max-w-md mx-auto space-y-2">
            <FileCheck className="h-8 w-8 mx-auto text-muted-foreground" />
            <h3 className="font-serif text-lg font-bold">Ledger Is Clear</h3>
            <p className="text-xs text-muted-foreground">
              Production entries and verification records will appear here as you create voice profiles and submit jobs.
            </p>
          </div>
        </Card>
      )}
    </div>
  );
}
