import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import type { AnalysisResult } from "@/hooks/useAnalysis";
import { AXIS_PROPS, TOOLTIP_PROPS } from "./chartTheme";

interface LightCurvesProps {
  results: AnalysisResult[];
  selected: AnalysisResult | undefined;
  onSelect: (id: number) => void;
}

/** Spread a view's bins evenly over the time range that AstroNet's preprocessing gives them. */
const toPoints = (view: number[], halfWidth: number) =>
  view.map((flux, index) => ({
    time: -halfWidth + (2 * halfWidth * (index + 0.5)) / view.length,
    flux,
  }));

/** Multiples of a round step (1, 2 or 5 times a power of ten) between two values. */
const roundTicks = (low: number, high: number, intervals: number) => {
  const roughStep = (high - low) / intervals;
  const magnitude = 10 ** Math.floor(Math.log10(roughStep));
  const step = magnitude * [1, 2, 5, 10].find((factor) => factor * magnitude >= roughStep)!;
  const first = Math.ceil(low / step);
  const count = Math.floor(high / step) - first + 1;
  return Array.from({ length: count }, (_, i) => Number(((first + i) * step).toPrecision(6)));
};

const LightCurveChart = ({ view, halfWidth, label }: { view: number[]; halfWidth: number; label: string }) => {
  const top = Math.max(0.5, Math.ceil(Math.max(...view) * 2) / 2);
  return (
    <div role="img" aria-label={label}>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={toPoints(view, halfWidth)} margin={{ top: 8, right: 16, bottom: 24, left: 8 }}>
          <CartesianGrid stroke="hsl(var(--border))" vertical={false} />
          <XAxis
            {...AXIS_PROPS}
            dataKey="time"
            type="number"
            domain={[-halfWidth, halfWidth]}
            ticks={roundTicks(-halfWidth, halfWidth, 6)}
            label={{ value: "Days from mid-transit", position: "bottom", fill: AXIS_PROPS.tick.fill, fontSize: 12 }}
          />
          <YAxis {...AXIS_PROPS} width={48} domain={[-1, top]} ticks={roundTicks(-1, top, 3)} />
          <Tooltip
            {...TOOLTIP_PROPS}
            cursor={false}
            labelFormatter={(time: number) => `${time.toFixed(3)} days from mid-transit`}
            formatter={(flux: number) => [flux.toFixed(3), "Relative brightness"]}
          />
          <Line
            dataKey="flux"
            stroke="hsl(var(--chart))"
            strokeWidth={view.length > 1000 ? 1 : 2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

const LightCurves = ({ results, selected, onSelect }: LightCurvesProps) => {
  if (!selected) {
    return (
      <Card>
        <CardContent className="py-12 text-center text-muted-foreground">
          No light curves yet. Upload your files and run the analysis.
        </CardContent>
      </Card>
    );
  }

  const { tce, globalView, localView } = selected;
  const halfPeriod = tce.period / 2;
  const name = `KIC ${tce.kepid}`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <Label htmlFor="light-curve-select">Signal</Label>
        <select
          id="light-curve-select"
          value={selected.id}
          onChange={(event) => onSelect(Number(event.target.value))}
          className="h-10 max-w-full rounded-md border border-border bg-card px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          {results.map((result) => (
            <option key={result.id} value={result.id}>
              KIC {result.tce.kepid}, period {result.tce.period.toFixed(3)} days, score {result.score.toFixed(3)}
            </option>
          ))}
        </select>
      </div>

      {localView.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-muted-foreground">
            The server did not return a light curve for this signal.
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Local view</CardTitle>
              <CardDescription>
                Close-up of the transit. Brightness is scaled so 0 is normal and -1 is the deepest point.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <LightCurveChart
                view={localView}
                halfWidth={Math.min(halfPeriod, 4 * tce.duration)}
                label={`${name}: brightness close to the transit`}
              />
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Global view</CardTitle>
              <CardDescription>One full orbit, with every recorded orbit averaged together</CardDescription>
            </CardHeader>
            <CardContent>
              <LightCurveChart
                view={globalView}
                halfWidth={halfPeriod}
                label={`${name}: brightness over one full orbit`}
              />
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};

export default LightCurves;
