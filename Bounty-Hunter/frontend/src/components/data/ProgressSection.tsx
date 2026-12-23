import { useEffect, useRef } from "react";
import { Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

interface ProgressSectionProps {
  progress: { done: number; total: number };
  isRunning: boolean;
  log: string[];
}

const ProgressSection = ({ progress: { done, total }, isRunning, log }: ProgressSectionProps) => {
  const logBox = useRef<HTMLOListElement>(null);

  // Keep the newest line in view.
  useEffect(() => {
    if (logBox.current) logBox.current.scrollTop = logBox.current.scrollHeight;
  }, [log]);

  if (log.length === 0) return null;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Analysis Progress</CardTitle>
          {isRunning && (
            <Badge variant="outline" className="border-primary text-primary">
              <Loader2 className="w-3 h-3 mr-2 animate-spin" />
              Processing
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Signals analysed</span>
            <span className="font-semibold">
              {done} of {total}
            </span>
          </div>
          <Progress value={total ? (done / total) * 100 : 0} className="h-2" aria-label="Signals analysed" />
        </div>
        <ol
          ref={logBox}
          role="log"
          tabIndex={0}
          aria-label="Analysis log"
          className="h-40 overflow-y-auto rounded-md border border-border bg-muted/30 p-4 space-y-1 font-mono text-xs text-muted-foreground"
        >
          {log.map((line, index) => (
            <li key={index}>{line}</li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
};

export default ProgressSection;
