import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

// Measured by running checkpoint 625 on the held-out test split of the Kepler DR24 catalogue.
const METRICS = [
  { label: "Accuracy", value: "96.3%" },
  { label: "Precision", value: "90.0%" },
  { label: "Recall", value: "94.4%" },
  { label: "AUC", value: "0.989" },
];

const ModelMetrics = () => (
  <Card>
    <CardHeader>
      <CardTitle>Model Performance</CardTitle>
      <CardDescription>
        Measured on 1,574 Kepler signals the model never saw in training, 360 of them planet candidates. These figures
        do not describe your own data.
      </CardDescription>
    </CardHeader>
    <CardContent>
      <dl className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {METRICS.map(({ label, value }) => (
          <div key={label} className="p-4 rounded-lg bg-muted/50">
            <dt className="text-sm text-muted-foreground mb-1">{label}</dt>
            <dd className="text-2xl font-bold">{value}</dd>
          </div>
        ))}
      </dl>
    </CardContent>
  </Card>
);

export default ModelMetrics;
