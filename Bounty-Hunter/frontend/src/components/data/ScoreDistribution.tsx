import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import type { AnalysisResult } from "@/hooks/useAnalysis";
import { classify, type Classification, type Thresholds } from "@/lib/tce";
import { AXIS_PROPS, TOOLTIP_PROPS } from "./chartTheme";

interface ScoreDistributionProps {
  results: AnalysisResult[];
  thresholds: Thresholds;
}

const BIN_COUNT = 20;
const CLASSES: Classification[] = ["CONFIRMED", "CANDIDATE", "FALSE POSITIVE"];

const toBins = (scores: number[]) => {
  const bins = Array.from({ length: BIN_COUNT }, (_, i) => ({ center: (i + 0.5) / BIN_COUNT, count: 0 }));
  for (const score of scores) bins[Math.min(Math.floor(score * BIN_COUNT), BIN_COUNT - 1)].count += 1;
  return bins;
};

const ScoreDistribution = ({ results, thresholds }: ScoreDistributionProps) => {
  if (results.length === 0) {
    return (
      <Card>
        <CardContent className="py-12 text-center text-muted-foreground">
          No scores yet. Upload your files and run the analysis.
        </CardContent>
      </Card>
    );
  }

  const scores = results.map((result) => result.score);
  const labels = scores.map((score) => classify(score, thresholds));
  const thresholdLine = (value: number, name: string, position: "insideTopLeft" | "insideTopRight") => (
    <ReferenceLine
      x={value}
      stroke="hsl(var(--muted-foreground))"
      strokeWidth={1.5}
      strokeDasharray="6 4"
      label={{ value: `${name} ${value.toFixed(2)}`, position, fill: "hsl(var(--foreground))", fontSize: 12 }}
    />
  );

  return (
    <Card>
      <CardHeader>
        <CardTitle>Score Distribution</CardTitle>
        <CardDescription>How many signals received each score, and where your thresholds fall</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <dl className="grid grid-cols-3 gap-4">
          {CLASSES.map((name) => (
            <div key={name} className="p-4 rounded-lg bg-muted/50">
              <dt className="text-sm text-muted-foreground mb-1">{name}</dt>
              <dd className="text-2xl font-bold">{labels.filter((label) => label === name).length}</dd>
            </div>
          ))}
        </dl>
        <div role="img" aria-label={`Histogram of ${results.length} scores from 0 to 1`}>
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={toBins(scores)} margin={{ top: 24, right: 16, bottom: 24, left: 8 }}>
              <CartesianGrid stroke="hsl(var(--border))" vertical={false} />
              <XAxis
                {...AXIS_PROPS}
                dataKey="center"
                type="number"
                domain={[0, 1]}
                ticks={[0, 0.2, 0.4, 0.6, 0.8, 1]}
                label={{ value: "Score", position: "bottom", fill: AXIS_PROPS.tick.fill, fontSize: 12 }}
              />
              <YAxis {...AXIS_PROPS} width={48} allowDecimals={false} />
              <Tooltip
                {...TOOLTIP_PROPS}
                cursor={{ fill: "hsl(var(--muted))", opacity: 0.4 }}
                labelFormatter={(center: number) =>
                  `Score ${(center - 0.5 / BIN_COUNT).toFixed(2)} to ${(center + 0.5 / BIN_COUNT).toFixed(2)}`
                }
                formatter={(count: number) => [count, "Signals"]}
              />
              <Bar
                dataKey="count"
                fill="hsl(var(--chart))"
                barSize={24}
                radius={[4, 4, 0, 0]}
                isAnimationActive={false}
              />
              {thresholdLine(thresholds.low, "Lower", "insideTopRight")}
              {thresholdLine(thresholds.high, "Upper", "insideTopLeft")}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
};

export default ScoreDistribution;
