import { useState, useRef } from "react";
import {
  useListVoiceProfiles,
  useCreateVoiceProfile,
  useDeleteVoiceProfile,
  useTestVoiceProfile,
  getListVoiceProfilesQueryKey,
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
  Mic,
  MicOff,
  Upload,
  Play,
  Trash2,
  ShieldCheck,
  Sparkles,
  AlertTriangle,
  Loader2,
  FileAudio,
  X,
} from "lucide-react";
import { useToast } from "@/hooks/use-toast";

const FATIHA_ARABIC = `بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ (1) الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ (2) الرَّحْمَٰنِ الرَّحِيمِ (3) مَالِكِ يَوْمِ الدِّينِ (4) إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ (5) اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ (6) صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ (7)`;

export function VoiceProfilesView() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const { data: profiles, isLoading } = useListVoiceProfiles();
  const createProfile = useCreateVoiceProfile();
  const deleteProfile = useDeleteVoiceProfile();
  const testProfile = useTestVoiceProfile();

  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [profileName, setProfileName] = useState("");
  const [transcript, setTranscript] = useState(FATIHA_ARABIC);
  const [isOwnVoice, setIsOwnVoice] = useState(false);
  const [allowCloning, setAllowCloning] = useState(false);
  const [audioBase64, setAudioBase64] = useState<string | null>(null);
  const [audioFileName, setAudioFileName] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  // Hidden file input reference
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Recording state
  const [isRecording, setIsRecording] = useState(false);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  // Testing state
  const [testingProfileId, setTestingProfileId] = useState<string | null>(null);
  const [testText, setTestText] = useState("سُبْحَانَ اللَّهِ وَبِحَمْدِهِ سُبْحَانَ اللَّهِ الْعَظِيمِ");
  const [testResults, setTestResults] = useState<Record<string, string>>({});

  const processAudioFile = (file: File) => {
    const isAudio =
      file.type.startsWith("audio/") ||
      file.name.match(/\.(mp3|wav|m4a|ogg|aac|flac|webm|opus|wma)$/i);

    if (!isAudio) {
      toast({
        title: "Unsupported File Format",
        description: "Please select an audio file (.mp3, .wav, .m4a, .ogg, etc.)",
        variant: "destructive",
      });
      return;
    }

    if (file.size > 50 * 1024 * 1024) {
      toast({
        title: "File Too Large",
        description: "Audio sample must be under 50 MB.",
        variant: "destructive",
      });
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      setAudioBase64(reader.result as string);
      setAudioFileName(`${file.name} (${(file.size / (1024 * 1024)).toFixed(1)} MB)`);
      toast({
        title: "Audio Loaded",
        description: `${file.name} is ready for voice profile creation.`,
      });
    };
    reader.onerror = () => {
      toast({
        title: "Read Error",
        description: "Failed to read the audio file.",
        variant: "destructive",
      });
    };
    reader.readAsDataURL(file);
  };

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      processAudioFile(file);
    }
    // Reset file input so selecting the same file again triggers onChange
    e.target.value = "";
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      processAudioFile(file);
    }
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorderRef.current = new MediaRecorder(stream);
      audioChunksRef.current = [];

      mediaRecorderRef.current.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorderRef.current.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: "audio/wav" });
        const reader = new FileReader();
        reader.onloadend = () => {
          setAudioBase64(reader.result as string);
          setAudioFileName(`Microphone Recording (${new Date().toLocaleTimeString()})`);
          toast({
            title: "Voice Recorded",
            description: "Clean audio sample captured from microphone.",
          });
        };
        reader.readAsDataURL(audioBlob);
        stream.getTracks().forEach((track) => track.stop());
      };

      mediaRecorderRef.current.start();
      setIsRecording(true);
    } catch {
      toast({
        title: "Microphone Access Denied",
        description: "Please grant browser microphone access or upload a file.",
        variant: "destructive",
      });
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
  };

  const clearAudio = () => {
    setAudioBase64(null);
    setAudioFileName(null);
  };

  const handleCreateProfile = () => {
    if (!profileName.trim()) {
      toast({ title: "Name Required", description: "Please enter a profile name.", variant: "destructive" });
      return;
    }
    if (!audioBase64) {
      toast({ title: "Audio Required", description: "Please upload or record reference audio.", variant: "destructive" });
      return;
    }
    if (!transcript.trim()) {
      toast({ title: "Transcript Required", description: "Please provide the Arabic reference transcript.", variant: "destructive" });
      return;
    }
    if (!isOwnVoice || !allowCloning) {
      toast({
        title: "Consent Mandatory",
        description: "You must confirm that this is your own voice and authorize cloning.",
        variant: "destructive",
      });
      return;
    }

    createProfile.mutate(
      {
        data: {
          name: profileName.trim(),
          engine: "f5tts_arabic",
          referenceTranscript: transcript.trim(),
          isOwnVoice: true,
          allowCloning: true,
          audioBase64,
        },
      },
      {
        onSuccess: () => {
          toast({ title: "Voice Profile Ready", description: "Profile saved in private studio storage." });
          queryClient.invalidateQueries({ queryKey: getListVoiceProfilesQueryKey() });
          setIsDialogOpen(false);
          setProfileName("");
          clearAudio();
        },
        onError: (err) => {
          toast({
            title: "Creation Failed",
            description: (err as any)?.data?.error || "Error creating profile",
            variant: "destructive",
          });
        },
      }
    );
  };

  const handleDelete = (id: string, name: string) => {
    if (!confirm(`Are you sure you want to delete profile "${name}"? This permanently removes its voice reference media.`)) return;
    deleteProfile.mutate(
      { id },
      {
        onSuccess: () => {
          toast({ title: "Deleted", description: `Voice profile ${name} removed.` });
          queryClient.invalidateQueries({ queryKey: getListVoiceProfilesQueryKey() });
        },
      }
    );
  };

  const handleRunTest = (id: string) => {
    setTestingProfileId(id);
    testProfile.mutate(
      { id, data: { text: testText } },
      {
        onSuccess: (res) => {
          setTestResults((prev) => ({ ...prev, [id]: res.audioUrl }));
          setTestingProfileId(null);
          toast({ title: "Test Audio Generated", description: "Listen to the voice verification output." });
        },
        onError: (err) => {
          setTestingProfileId(null);
          toast({
            title: "Test Failed",
            description: (err as any)?.data?.error || "Error generating test sample",
            variant: "destructive",
          });
        },
      }
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-primary font-serif">Voice Profiles</h2>
          <p className="text-sm text-muted-foreground">
            Create reusable private voice profiles from your own clean recordings. 1 Surah (Al-Fatiha) is sufficient for a zero-shot acoustic seed.
          </p>
        </div>

        <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
          <DialogTrigger asChild>
            <Button className="gap-2">
              <Mic className="h-4 w-4" />
              New Voice Profile
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="font-serif text-xl">Create Personal Voice Profile</DialogTitle>
              <DialogDescription>
                Upload or record your clean voice recitation. Third-party voice conversion is strictly disallowed.
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-4 py-3">
              <div className="space-y-2">
                <Label htmlFor="vname">Profile Name</Label>
                <Input
                  id="vname"
                  placeholder="e.g. My Recitation Profile (Al-Fatiha seed)"
                  value={profileName}
                  onChange={(e) => setProfileName(e.target.value)}
                />
              </div>

              {/* Audio Upload / Record Section */}
              <div className="space-y-2">
                <Label>Reference Audio (WAV or MP3, 10–60s recommended)</Label>

                {/* Hidden native input triggered programmatically */}
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="audio/*,.mp3,.wav,.m4a,.ogg,.flac,.aac,.webm,.opus,.wma"
                  className="hidden"
                  onChange={handleFileInputChange}
                />

                <div
                  onDrop={handleDrop}
                  onDragOver={handleDragOver}
                  onDragLeave={handleDragLeave}
                  className={`border-2 border-dashed rounded-xl p-4 text-center transition-colors ${
                    isDragging
                      ? "border-primary bg-primary/5"
                      : "border-muted-foreground/25 hover:border-muted-foreground/40 bg-muted/10"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-center gap-3">
                    <Button
                      type="button"
                      variant="outline"
                      className="gap-2 cursor-pointer shadow-sm hover:bg-muted"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      <Upload className="h-4 w-4 text-primary" />
                      Upload Audio File
                    </Button>

                    <span className="text-xs text-muted-foreground font-medium">or</span>

                    <Button
                      type="button"
                      variant={isRecording ? "destructive" : "secondary"}
                      className="gap-2 cursor-pointer shadow-sm"
                      onClick={isRecording ? stopRecording : startRecording}
                    >
                      {isRecording ? <MicOff className="h-4 w-4 animate-pulse" /> : <Mic className="h-4 w-4" />}
                      {isRecording ? "Stop Recording" : "Record with Mic"}
                    </Button>
                  </div>

                  <p className="text-[11px] text-muted-foreground mt-2">
                    Click to browse or drag & drop MP3, WAV, M4A, or FLAC file here (up to 50 MB)
                  </p>
                </div>

                {audioBase64 && (
                  <div className="mt-2 p-3 bg-muted/40 border border-muted rounded-lg flex items-center justify-between gap-3 animate-in fade-in duration-300">
                    <div className="flex items-center gap-2 min-w-0">
                      <FileAudio className="h-4 w-4 text-primary flex-shrink-0" />
                      <span className="text-xs font-medium truncate max-w-[200px] sm:max-w-xs">
                        {audioFileName || "Audio loaded"}
                      </span>
                    </div>

                    <div className="flex items-center gap-2 flex-shrink-0">
                      <audio src={audioBase64} controls className="h-8 max-w-[200px]" />
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        className="h-7 w-7 text-muted-foreground hover:text-destructive"
                        onClick={clearAudio}
                      >
                        <X className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                )}
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <Label htmlFor="vtrans">Arabic Reference Transcript</Label>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="text-xs h-6"
                    onClick={() => setTranscript(FATIHA_ARABIC)}
                  >
                    Paste Surah Al-Fatiha
                  </Button>
                </div>
                <Textarea
                  id="vtrans"
                  dir="rtl"
                  rows={4}
                  className="font-arabic text-lg text-right"
                  value={transcript}
                  onChange={(e) => setTranscript(e.target.value)}
                />
              </div>

              <Alert className="bg-amber-500/10 border-amber-500/30 text-amber-900 dark:text-amber-200">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                <AlertTitle className="text-xs font-semibold uppercase tracking-wider">Engine License Notice</AlertTitle>
                <AlertDescription className="text-xs">
                  F5-TTS Arabic pretrained weights are distributed under CC-BY-NC (Non-Commercial). This platform does not promise monetized YouTube safety with non-commercial weights.
                </AlertDescription>
              </Alert>

              <div className="space-y-3 pt-2 border-t">
                <div className="flex items-start space-x-2">
                  <Checkbox
                    id="ownVoice"
                    checked={isOwnVoice}
                    onCheckedChange={(checked) => setIsOwnVoice(!!checked)}
                  />
                  <Label htmlFor="ownVoice" className="text-xs leading-normal cursor-pointer">
                    <strong>I confirm this is my own voice.</strong> I have not uploaded any recording of another reciter or third party.
                  </Label>
                </div>

                <div className="flex items-start space-x-2">
                  <Checkbox
                    id="allowClone"
                    checked={allowCloning}
                    onCheckedChange={(checked) => setAllowCloning(!!checked)}
                  />
                  <Label htmlFor="allowClone" className="text-xs leading-normal cursor-pointer">
                    <strong>Consent & Authorization:</strong> I explicitly authorize cloning of this voice recording for private Islamic production in this studio.
                  </Label>
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button variant="outline" onClick={() => setIsDialogOpen(false)}>
                Cancel
              </Button>
              <Button onClick={handleCreateProfile} disabled={createProfile.isPending || !audioBase64}>
                {createProfile.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Create Voice Profile
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {isLoading ? (
        <div className="flex justify-center p-12">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </div>
      ) : profiles && profiles.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {profiles.map((profile) => (
            <Card key={profile.id} className="relative overflow-hidden border shadow-sm">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-lg font-serif">{profile.name}</CardTitle>
                    <CardDescription className="text-xs">ID: {profile.id}</CardDescription>
                  </div>
                  <Badge variant="outline" className="gap-1 bg-emerald-500/10 text-emerald-600 border-emerald-500/30">
                    <ShieldCheck className="h-3 w-3" /> Consented
                  </Badge>
                </div>
              </CardHeader>

              <CardContent className="space-y-3 pb-3">
                <div className="p-2 bg-muted/40 rounded flex items-center justify-between text-xs">
                  <span className="text-muted-foreground">Reference Duration:</span>
                  <span className="font-mono font-medium">{profile.durationSeconds ? `${profile.durationSeconds}s` : "Analyzed"}</span>
                </div>

                <div className="space-y-1">
                  <span className="text-xs text-muted-foreground font-medium">Acoustic Reference Clip</span>
                  <audio src={`${profile.referenceAudioUrl}?v=${profile.createdAt}`} controls preload="metadata" className="w-full h-8" />
                </div>

                <div className="p-2 bg-muted/20 rounded border border-muted text-right font-arabic text-sm line-clamp-2" dir="rtl">
                  {profile.referenceTranscript}
                </div>

                {/* Inline Test Panel */}
                <div className="pt-2 border-t space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold flex items-center gap-1 text-primary">
                      <Sparkles className="h-3 w-3" /> Zero-Shot Voice Test
                    </span>
                    <Button
                      size="sm"
                      variant="secondary"
                      className="h-7 text-xs gap-1"
                      disabled={testingProfileId === profile.id}
                      onClick={() => handleRunTest(profile.id)}
                    >
                      {testingProfileId === profile.id ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        <Play className="h-3 w-3" />
                      )}
                      Test Sentence
                    </Button>
                  </div>

                  {testResults[profile.id] && (
                    <div className="p-2 bg-primary/5 border border-primary/20 rounded space-y-1">
                      <span className="text-[11px] text-primary font-medium">Test Output Audio:</span>
                      <audio src={`${testResults[profile.id]}?v=${Date.now()}`} controls preload="metadata" className="w-full h-7" autoPlay />
                    </div>
                  )}
                </div>
              </CardContent>

              <CardFooter className="pt-2 pb-3 border-t flex justify-between items-center text-xs text-muted-foreground">
                <span className="text-[11px]">Signed: {new Date(profile.consent.signedAt).toLocaleDateString()}</span>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-7 text-destructive hover:bg-destructive/10 gap-1"
                  onClick={() => handleDelete(profile.id, profile.name)}
                >
                  <Trash2 className="h-3.5 w-3.5" /> Delete
                </Button>
              </CardFooter>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="p-12 text-center border-dashed">
          <div className="max-w-md mx-auto space-y-3">
            <div className="h-12 w-12 rounded-full bg-primary/10 flex items-center justify-center mx-auto text-primary">
              <Mic className="h-6 w-6" />
            </div>
            <h3 className="font-serif text-lg font-bold">No Voice Profiles Yet</h3>
            <p className="text-sm text-muted-foreground">
              Register your own voice profile by recording or uploading a clean recitation of Surah Al-Fatiha or short speech.
            </p>
            <Button onClick={() => setIsDialogOpen(true)} className="gap-2">
              <Mic className="h-4 w-4" /> Create First Profile
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
}
