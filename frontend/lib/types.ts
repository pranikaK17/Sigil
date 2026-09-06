/** Shapes mirror what backend/app/main.py actually returns. */

export type ModelRow = {
  name: string;
  family: string;
  feature_path: string;
  auroc: number;
  auprc: number;
  sensitivity: number;
  specificity: number;
  f1: number;
  ece: number;
  brier: number;
  auroc_lo: number;
  auroc_hi: number;
  auroc_per_fold: number[];
  auroc_fold_sd: number;
  train_seconds: number;
  infer_ms: number;
  sensitivity_at_95_specificity: number;
  specificity_at_95_sensitivity: number;
};

export type Metrics = {
  task: string;
  n_folds: number;
  panel_size: number;
  seed: number;
  arm: string;
  label: string;
  models: ModelRow[];
  primary_comparison?: Comparison | null;
  substitute_comparison?: Comparison | null;
};

export type Comparison = {
  quantum: string;
  classical: string;
  computed: boolean;
  delta_auroc: number | null;
  delta_lo: number | null;
  delta_hi: number | null;
  verdict: string;
  statement: string;
  n_bootstrap: number;
  paired: boolean;
  note?: string;
};

export type Dataset = {
  arm: string;
  label: string;
  dataset_id: string;
  task: string;
  positive_class: string;
  n_samples: number;
  n_features: number;
  n_folds: number;
  seed: number | null;
  grouped: boolean;
  group_key: string | null;
  n_groups: number | null;
  split_source: string | null;
  folds: { k: number; n_train: number; n_calib: number; n_test: number }[];
  quality: Record<string, unknown> | null;
};

export type Panel = {
  fold: number;
  selected_names: string[];
  selected: number[];
  stability: Record<string, number>;
  stability_seeds: number;
  n_input: number;
  n_screened: number;
  n_selected: number;
  strength: Record<string, number>;
  summary?: Record<string, unknown> | null;
  objectives?: Record<string, unknown>;
  shared_failure?: number;
};

export type Quantum = {
  arm: string;
  fold: number;
  config: {
    n_qubits: number;
    bandwidth: number;
    framework: string;
    simulator: string;
    encoding: string;
    readout: string;
    kernel: string;
    circuit_evaluations: string;
    fitted_on: string;
    seed: number;
    sweep_values: number[];
    folds?: unknown[];
  };
  fold_stats: Record<string, number | string | null> | null;
  kernel_preview: number[][] | null;
};

export type Predictions = {
  arm: string;
  model: string;
  n: number;
  y: number[];
  p: number[];
  fold: number[];
};

export type Seal = {
  hash: string;
  sealed_on: string;
  algorithm: string;
  files: string[];
  url: string;
  published: boolean;
};

export type Verdict = {
  arm: string;
  primary_comparison: Comparison;
  substitute_comparison: Comparison | null;
  confidence_intervals: Record<string, unknown>;
};

export type ShapPayload = {
  arm: string;
  fold: number;
  model: string;
  explainer: string;
  background: string;
  n_markers: number;
  markers: string[];
  ranking: { marker: string; mean_abs_shap: number; mean_signed_shap: number }[];
};

export type IngestProfile = {
  filename: string;
  stored_at: string;
  n_rows: number;
  n_columns: number;
  n_numeric_columns: number;
  missing_cells: number;
  missing_fraction: number;
  columns_preview: string[];
  label_candidates: {
    column: string;
    values: string[];
    counts: Record<string, number>;
    minority_fraction: number;
  }[];
  usable: boolean;
  notes: string[];
  next_command: string;
};

export type TrainEvent = {
  stage: "start" | "fold_start" | "fold_done" | "done" | "timeout" | "error";
  demo: boolean;
  message?: string;
  fold?: number;
  n_train?: number;
  n_test?: number;
  markers?: string[];
  auroc?: number | null;
  live_auroc?: number | null;
  cached_auroc?: number | null;
  elapsed?: number;
  deadline_seconds?: number;
};
