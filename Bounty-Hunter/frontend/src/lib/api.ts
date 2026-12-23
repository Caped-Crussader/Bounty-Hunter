import type { Classification, Tce } from "./tce";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface LightCurveResult {
  /** Probability that the signal is a planet candidate. */
  score: number;
  globalView: number[];
  localView: number[];
  /** True when the server has no trained model loaded, so the score is meaningless. */
  isPlaceholder: boolean;
}

export interface ExportRow extends Tce {
  score: number;
  prediction: number;
  classification: Classification;
}

/** The server answered, but could not do what was asked. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function post(path: string, init: RequestInit): Promise<Response> {
  const response = await fetch(`${API_BASE_URL}${path}`, { method: "POST", ...init });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : response.statusText;
    throw new ApiError(detail || `HTTP ${response.status}`, response.status);
  }
  return response;
}

/** Score one TCE from its star's light-curve files. */
export async function classifyLightCurve(tce: Tce, files: File[], signal: AbortSignal): Promise<LightCurveResult> {
  const form = new FormData();
  files.forEach((file) => form.append("fits_files", file));
  form.append("period", String(tce.period));
  form.append("t0", String(tce.t0));
  form.append("duration", String(tce.duration));

  const response = await post("/api/predict", { body: form, signal });
  const body = await response.json();
  const { prediction, confidence_score: confidence } = body.predictions[0];
  return {
    // The API reports confidence in the predicted class, whichever class that is.
    score: prediction === 1 ? confidence : 1 - confidence,
    globalView: body.visualizations.global_view,
    localView: body.visualizations.local_view,
    isPlaceholder: body.is_placeholder,
  };
}

export async function exportCsv(predictions: ExportRow[]): Promise<Blob> {
  const response = await post("/api/download-csv", {
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ predictions }),
  });
  return response.blob();
}
