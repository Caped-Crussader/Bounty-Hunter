-- 0001_create_predictions_table.sql
CREATE TABLE IF NOT EXISTS public.predictions (
  id BIGSERIAL PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  input_features jsonb NOT NULL,
  prediction text NOT NULL,
  confidence_score double precision
);
