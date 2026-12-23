import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

// The `local_global` configuration in backend/exoplanet-ml/astronet/astro_cnn_model/configurations.py.
const LAYERS = [
  { name: "Input length", local: 201, global: 2001 },
  { name: "Convolutional blocks", local: 2, global: 5 },
  { name: "Layers per block", local: 2, global: 2 },
  { name: "Initial filters", local: 16, global: 16 },
  { name: "Filter growth per block", local: 2, global: 2 },
  { name: "Kernel size", local: 5, global: 5 },
  { name: "Pool size", local: 7, global: 5 },
  { name: "Pool strides", local: 2, global: 2 },
];

const ModelConfiguration = () => (
  <Card>
    <CardHeader>
      <CardTitle>Model Configuration</CardTitle>
      <CardDescription>
        How the network was built. It reads two views of each light curve, then combines them in 4 fully connected
        layers of 512 units.
      </CardDescription>
    </CardHeader>
    <CardContent>
      <details>
        <summary className="cursor-pointer text-sm font-medium">Show layer settings</summary>
        <Table className="mt-4">
          <TableHeader>
            <TableRow>
              <TableHead>Setting</TableHead>
              <TableHead className="text-right">Local view</TableHead>
              <TableHead className="text-right">Global view</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {LAYERS.map(({ name, local, global }) => (
              <TableRow key={name}>
                <TableCell>{name}</TableCell>
                <TableCell className="text-right tabular-nums">{local}</TableCell>
                <TableCell className="text-right tabular-nums">{global}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </details>
    </CardContent>
  </Card>
);

export default ModelConfiguration;
