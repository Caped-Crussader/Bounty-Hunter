import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";

const MODELS = [
  {
    id: "cnn",
    name: "CNN Model",
    description: "AstroNet convolutional network that recognises transit shapes in light curves",
    available: true,
  },
  {
    id: "fc",
    name: "Fully Connected Model",
    description: "Not trained yet",
    available: false,
  },
];

const ModelSelector = () => (
  <Card>
    <CardHeader>
      <CardTitle>Model Selection</CardTitle>
      <CardDescription>The model used to classify your light curves</CardDescription>
    </CardHeader>
    <CardContent>
      <RadioGroup value="cnn" className="grid sm:grid-cols-2 gap-4">
        {MODELS.map((model) => (
          <div key={model.id}>
            <RadioGroupItem value={model.id} id={model.id} disabled={!model.available} className="peer sr-only" />
            <Label
              htmlFor={model.id}
              className="flex h-full flex-col items-center rounded-md border-2 border-border p-4 text-center peer-data-[state=checked]:border-primary peer-disabled:opacity-60"
            >
              <span className="text-lg font-semibold">{model.name}</span>
              <span className="text-sm text-muted-foreground mt-2">{model.description}</span>
            </Label>
          </div>
        ))}
      </RadioGroup>
    </CardContent>
  </Card>
);

export default ModelSelector;
