import { useMemo, useState } from "react";
import { AlertCircle } from "lucide-react";
import FileUploadSection from "@/components/data/FileUploadSection";
import LightCurves from "@/components/data/LightCurves";
import ModelConfiguration from "@/components/data/ModelConfiguration";
import ModelMetrics from "@/components/data/ModelMetrics";
import ModelSelector from "@/components/data/ModelSelector";
import ProgressSection from "@/components/data/ProgressSection";
import ResultsTable from "@/components/data/ResultsTable";
import ScoreDistribution from "@/components/data/ScoreDistribution";
import ThresholdSliders from "@/components/data/ThresholdSliders";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAnalysis } from "@/hooks/useAnalysis";
import type { Tce, Thresholds } from "@/lib/tce";

const Data = () => {
  const [tces, setTces] = useState<Tce[]>([]);
  const [stars, setStars] = useState<Map<string, File[]>>(new Map());
  const [thresholds, setThresholds] = useState<Thresholds>({ low: 0.3, high: 0.7 });
  const [tab, setTab] = useState("table");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const { results, log, error, progress, isRunning, run, cancel } = useAnalysis();

  const jobs = useMemo(
    () => tces.flatMap((tce) => (stars.has(tce.kepid) ? [{ tce, files: stars.get(tce.kepid)! }] : [])),
    [tces, stars],
  );
  const selected = results.find((result) => result.id === selectedId) ?? results[0];

  const showLightCurve = (id: number) => {
    setSelectedId(id);
    setTab("lightcurve");
  };

  return (
    <div className="min-h-screen p-6">
      <div className="max-w-7xl mx-auto space-y-6">
        <header>
          <h1 className="text-4xl font-bold mb-2 bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
            Exoplanet Detection Analysis
          </h1>
          <p className="text-muted-foreground">
            Classify Kepler transit signals with a neural network trained on NASA data
          </p>
        </header>

        <ModelSelector />

        <FileUploadSection
          onTcesChange={setTces}
          onStarsChange={setStars}
          tceCount={tces.length}
          stars={stars}
          readyCount={jobs.length}
          isRunning={isRunning}
          onRun={() => {
            setSelectedId(null);
            run(jobs);
          }}
          onCancel={cancel}
        />

        {error && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {results.some((result) => result.isPlaceholder) && (
          <Alert variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              The server is using a placeholder model, so these scores are not real predictions.
            </AlertDescription>
          </Alert>
        )}

        <ProgressSection progress={progress} isRunning={isRunning} log={log} />
        <ThresholdSliders thresholds={thresholds} onChange={setThresholds} />

        <Tabs value={tab} onValueChange={setTab}>
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="table">Results</TabsTrigger>
            <TabsTrigger value="lightcurve">Light curves</TabsTrigger>
            <TabsTrigger value="distribution">Distribution</TabsTrigger>
          </TabsList>
          <TabsContent value="table">
            <ResultsTable results={results} thresholds={thresholds} onShowLightCurve={showLightCurve} />
          </TabsContent>
          <TabsContent value="lightcurve">
            <LightCurves results={results} selected={selected} onSelect={setSelectedId} />
          </TabsContent>
          <TabsContent value="distribution">
            <ScoreDistribution results={results} thresholds={thresholds} />
          </TabsContent>
        </Tabs>

        <ModelMetrics />
        <ModelConfiguration />
      </div>
    </div>
  );
};

export default Data;
