import { useState } from "react";
import { Download } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { AnalysisResult } from "@/hooks/useAnalysis";
import { exportCsv } from "@/lib/api";
import { classify, type Thresholds } from "@/lib/tce";

interface ResultsTableProps {
  results: AnalysisResult[];
  thresholds: Thresholds;
  onShowLightCurve: (id: number) => void;
}

const BADGE_VARIANTS = {
  CONFIRMED: "default",
  CANDIDATE: "secondary",
  "FALSE POSITIVE": "destructive",
} as const;

const ResultsTable = ({ results, thresholds, onShowLightCurve }: ResultsTableProps) => {
  const [exportError, setExportError] = useState(false);

  const handleExport = async () => {
    setExportError(false);
    try {
      const blob = await exportCsv(
        results.map(({ tce, score }) => {
          const classification = classify(score, thresholds);
          return { ...tce, score, prediction: classification === "FALSE POSITIVE" ? 0 : 1, classification };
        }),
      );
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "predictions.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setExportError(true);
    }
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <CardTitle>Prediction Results</CardTitle>
            <CardDescription>The score is the model's probability that the signal is a planet</CardDescription>
          </div>
          <Button onClick={handleExport} disabled={results.length === 0}>
            <Download className="w-4 h-4 mr-2" />
            Export CSV
          </Button>
        </div>
        {exportError && (
          <p role="alert" className="text-sm text-destructive">
            The export failed. Check that the backend is running.
          </p>
        )}
      </CardHeader>
      <CardContent>
        {results.length === 0 ? (
          <p className="py-8 text-center text-muted-foreground">
            No results yet. Upload your files and run the analysis.
          </p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Kepler ID</TableHead>
                <TableHead className="text-right">Period (days)</TableHead>
                <TableHead className="text-right">Epoch (BKJD)</TableHead>
                <TableHead className="text-right">Duration (days)</TableHead>
                <TableHead className="text-right">Score</TableHead>
                <TableHead>Classification</TableHead>
                <TableHead>
                  <span className="sr-only">Light curve</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {results.map(({ id, tce, score }) => {
                const classification = classify(score, thresholds);
                return (
                  <TableRow key={id}>
                    <TableCell className="font-mono">{tce.kepid}</TableCell>
                    <TableCell className="text-right tabular-nums">{tce.period.toFixed(4)}</TableCell>
                    <TableCell className="text-right tabular-nums">{tce.t0.toFixed(3)}</TableCell>
                    <TableCell className="text-right tabular-nums">{tce.duration.toFixed(4)}</TableCell>
                    <TableCell className="text-right tabular-nums font-semibold">{score.toFixed(3)}</TableCell>
                    <TableCell>
                      <Badge variant={BADGE_VARIANTS[classification]}>{classification}</Badge>
                    </TableCell>
                    <TableCell>
                      <Button variant="link" size="sm" onClick={() => onShowLightCurve(id)}>
                        View light curve
                      </Button>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
};

export default ResultsTable;
