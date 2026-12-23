import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Slider } from "@/components/ui/slider";
import type { Thresholds } from "@/lib/tce";

interface ThresholdSlidersProps {
  thresholds: Thresholds;
  onChange: (thresholds: Thresholds) => void;
}

const ThresholdSliders = ({ thresholds: { low, high }, onChange }: ThresholdSlidersProps) => (
  <Card>
    <CardHeader>
      <CardTitle>Classification Thresholds</CardTitle>
      <CardDescription>
        Choose how scores become labels. Changes apply to the results right away. "Confirmed" only means a score above
        the upper threshold; confirming a real planet takes follow-up observations.
      </CardDescription>
    </CardHeader>
    <CardContent className="space-y-6">
      <Slider
        value={[low, high]}
        onValueChange={([newLow, newHigh]) => onChange({ low: newLow, high: newHigh })}
        min={0}
        max={1}
        step={0.01}
        thumbLabels={["Lower threshold", "Upper threshold"]}
      />
      <div className="grid grid-cols-3 gap-4 text-center text-sm">
        <div className="space-y-2">
          <Badge variant="destructive">FALSE POSITIVE</Badge>
          <p className="text-muted-foreground">below {low.toFixed(2)}</p>
        </div>
        <div className="space-y-2">
          <Badge variant="secondary">CANDIDATE</Badge>
          <p className="text-muted-foreground">
            {low.toFixed(2)} to {high.toFixed(2)}
          </p>
        </div>
        <div className="space-y-2">
          <Badge>CONFIRMED</Badge>
          <p className="text-muted-foreground">above {high.toFixed(2)}</p>
        </div>
      </div>
    </CardContent>
  </Card>
);

export default ThresholdSliders;
