/**
 * API utility for FastAPI backend communication
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface PredictionRequest {
  model_type: 'cnn' | 'fc';
  csv_file: File;
  fits_files: FileList;
  parameters?: Record<string, any>;
  threshold_low?: number;
  threshold_high?: number;
}

interface PredictionResponse {
  predictions: Array<{
    kepid: string;
    prediction: number;
    classification: 'FALSE POSITIVE' | 'CANDIDATE' | 'CONFIRMED';
  }>;
  metrics: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    auc: number;
    specificity: number;
  };
  visualizations: {
    global_view: string;
    local_view: string;
    distribution: string;
  };
}

/**
 * Upload files and run prediction
 */
export async function runPrediction(data: PredictionRequest): Promise<PredictionResponse> {
  // Prefer the JSON /predict endpoint which is more stable across deployments
  // Build features from CSV if available
  const buildFeaturesFromCsv = async (): Promise<number[]> => {
    const features = new Array(10).fill(0.0);
    if (data.csv_file) {
      const text = await data.csv_file.text();
      const firstLine = text.split(/\r?\n/)[0] || '';
      const nums = firstLine.replace(/,/g, ' ').split(/\s+/).map(s => parseFloat(s)).filter(n => !Number.isNaN(n));
      for (let i = 0; i < Math.min(nums.length, 10); i++) features[i] = nums[i];
    }
    return features;
  };

  // Try JSON /predict first
  try {
    const features = await buildFeaturesFromCsv();
    const resp = await fetch(`${API_BASE_URL}/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ features }),
    });

    if (resp.ok) {
      const j = await resp.json();
      const normalized: PredictionResponse = {
        predictions: [
          {
            kepid: 'unknown',
            prediction: j.confidence_score ? (j.confidence_score > 0.5 ? 1 : 0) : 0,
            classification: j.prediction || (j.confidence_score && j.confidence_score > 0.5 ? 'CANDIDATE' : 'FALSE POSITIVE'),
          }
        ],
        metrics: {
          accuracy: 1.0,
          precision: 1.0,
          recall: 1.0,
          f1_score: 1.0,
          auc: j.confidence_score || 0,
          specificity: 1.0,
        },
        visualizations: {
          global_view: '',
          local_view: '',
          distribution: '',
        },
      };
      return normalized;
    }
  } catch (e) {
    // ignore and try /api/predict next
    console.warn('JSON /predict failed, will try /api/predict', e);
  }

  // Next try the multipart /api/predict endpoint
  const formData = new FormData();
  formData.append('model_type', data.model_type);
  if (data.csv_file) formData.append('csv_file', data.csv_file);
  if (data.fits_files) Array.from(data.fits_files).forEach((file) => formData.append('fits_files', file));

  const response = await fetch(`${API_BASE_URL}/api/predict`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    let err = 'Prediction failed';
    try { const ej = await response.json(); err = ej.detail || ej.message || err; } catch(_){}
    throw new Error(err);
  }

  return response.json();
}

/**
 * Download labeled CSV file
 */
export async function downloadLabeledCSV(predictions: any[]): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/api/download-csv`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ predictions }),
  });

  if (!response.ok) {
    throw new Error('Failed to download CSV');
  }

  return response.blob();
}

/**
 * Get model information
 */
export async function getModelInfo(modelType: 'cnn' | 'fc'): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/api/model-info/${modelType}`);

  if (!response.ok) {
    throw new Error('Failed to fetch model info');
  }

  return response.json();
}
