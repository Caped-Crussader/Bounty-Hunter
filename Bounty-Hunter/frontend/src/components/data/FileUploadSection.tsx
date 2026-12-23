import { useState, type ChangeEvent } from "react";
import { File as FileIcon, FileText, Play, Square } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { groupFitsByStar, parseTceCsv, type Tce } from "@/lib/tce";

interface FileUploadSectionProps {
  onTcesChange: (tces: Tce[]) => void;
  onStarsChange: (stars: Map<string, File[]>) => void;
  tceCount: number;
  stars: Map<string, File[]>;
  readyCount: number;
  isRunning: boolean;
  onRun: () => void;
  onCancel: () => void;
}

const plural = (count: number, noun: string) => `${count.toLocaleString()} ${noun}${count === 1 ? "" : "s"}`;

const FileUploadSection = ({
  onTcesChange,
  onStarsChange,
  tceCount,
  stars,
  readyCount,
  isRunning,
  onRun,
  onCancel,
}: FileUploadSectionProps) => {
  const [csvError, setCsvError] = useState<string | null>(null);
  const [skipped, setSkipped] = useState(0);

  const handleCsv = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    setCsvError(null);
    setSkipped(0);
    if (!file) return onTcesChange([]);
    try {
      const parsed = parseTceCsv(await file.text());
      setSkipped(parsed.skipped);
      onTcesChange(parsed.tces);
    } catch (error) {
      setCsvError(error instanceof Error ? error.message : "The CSV file could not be read.");
      onTcesChange([]);
    }
  };

  const fileCount = [...stars.values()].reduce((sum, files) => sum + files.length, 0);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Data Input</CardTitle>
        <CardDescription>
          Upload a CSV file of transit signals and the Kepler light curves for the same stars
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="space-y-2">
          <Label htmlFor="csv-upload" className="text-base font-semibold">
            CSV file
          </Label>
          <p id="csv-help" className="text-sm text-muted-foreground">
            Required columns: kepid, tce_period (days), tce_time0bk (days), tce_duration (hours), as in the NASA
            Exoplanet Archive
          </p>
          <Input
            id="csv-upload"
            type="file"
            accept=".csv"
            aria-describedby="csv-help"
            disabled={isRunning}
            onChange={handleCsv}
          />
          {csvError && (
            <p role="alert" className="text-sm text-destructive">
              {csvError}
            </p>
          )}
        </div>

        <div className="space-y-2">
          <Label htmlFor="fits-upload" className="text-base font-semibold">
            FITS folder
          </Label>
          <p id="fits-help" className="text-sm text-muted-foreground">
            A folder of long-cadence files, such as kplr011442793-2009166043257_llc.fits. Subfolders are included.
          </p>
          <Input
            id="fits-upload"
            type="file"
            multiple
            aria-describedby="fits-help"
            disabled={isRunning}
            onChange={(event) => onStarsChange(groupFitsByStar(Array.from(event.target.files ?? [])))}
            {...{ webkitdirectory: "" }}
          />
        </div>

        <div className="pt-4 border-t border-border flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1 text-sm text-muted-foreground" aria-live="polite">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4" />
              CSV: {tceCount ? plural(tceCount, "TCE") : "none loaded"}
              {skipped > 0 && ` (${plural(skipped, "row")} skipped: missing or invalid values)`}
            </div>
            <div className="flex items-center gap-2">
              <FileIcon className="w-4 h-4" />
              FITS: {fileCount ? `${plural(fileCount, "file")} for ${plural(stars.size, "star")}` : "none loaded"}
            </div>
            {tceCount > 0 && fileCount > 0 && (
              <p className="text-foreground">
                {readyCount
                  ? `${plural(readyCount, "TCE")} ready to analyse`
                  : "No star in the CSV has a matching FITS file"}
              </p>
            )}
          </div>
          {isRunning ? (
            <Button variant="outline" onClick={onCancel}>
              <Square className="w-4 h-4 mr-2" />
              Cancel
            </Button>
          ) : (
            <Button onClick={onRun} disabled={readyCount === 0}>
              <Play className="w-4 h-4 mr-2" />
              Run analysis
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
};

export default FileUploadSection;
