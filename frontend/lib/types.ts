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

/** What a stored probability means for an arm.
 *
 * p is always P(positive_class). On arm C the positive class is NORM, so p is
 * P(healthy) and the clinical number is 1 - p. Screens must read this before
 * labelling a probability or colouring a tier.
 *
 * `positive_class_is_healthy` is null when the backend has not declared an
 * orientation for the arm; in that case a screen must say so rather than pick
 * a direction.
 */
export type Orientation = {
  positive_class: string;
  positive_class_is_healthy: boolean | null;
  probability_means: string | null;
  orientation_declared: boolean;
  task?: string;
};

export type Predictions = {
  arm: string;
  model: string;
  n: number;
  y: number[];
  p: number[];
  fold: number[];
  orientation: Orientation | null;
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

/** Live single-ECG inference (arm C). See app/clinic/page.tsx. */
export type LiveStatus = {
  arm: string;
  dataset: string;
  task: string;
  positive_class: string;
  positive_class_is_healthy: boolean;
  clinical_note: string;
  models: string[];
  headline_model: string;
  best_model_on_this_arm: string;
  best_model_note: string;
  n_folds: number;
  folds: { fold: number; panel: string[]; gamma: number; n_test: number }[];
  guards: Record<string, string>;
  versions: Record<string, string>;
  /** The warm inference worker. `warm: false` means the next call is the slow one. */
  worker: {
    warm: boolean;
    calls_served: number;
    up_seconds: number | null;
    last_error: string | null;
  };
};

export type LiveRecords = {
  n: number;
  records: { ecg_id: string; held_out_fold: number }[];
  note: string;
};

export type LivePrediction = {
  ready: true;
  arm: string;
  model: string;
  positive_class: string;
  positive_class_is_healthy: boolean;
  /** P(NORM) — the sealed scale. NOT the clinical number. */
  p_norm: number;
  /** P(abnormal) = 1 - p_norm. This is what a clinician reads. */
  p_abnormal: number;
  sealed_tier: "low" | "medium" | "high";
  clinical_tier: "low_concern" | "indeterminate" | "high_concern";
  tier_cuts: { low: number; high: number };
  confidence: number;
  abstain_threshold: number | null;
  decision: "answer" | "abstain";
  action: string;
  action_note: string;
  routing: { mode: string; folds_used: number[]; reason: string };
  comparators: Record<string, { p_abnormal: number }>;
  fold_spread?: { min: number; max: number; per_fold: number[]; disagreement: number };
  /** Leave-one-marker-out deltas. NOT SHAP — not additive. */
  markers?: {
    marker: string;
    z: number;
    train_percentile: number;
    occlusion_delta_p_abnormal: number;
    /**
     * Plain-language description of what the marker MEASURES, welded on by
     * backend/app/plain.py. Never a clinical reading — no artifact in this
     * project maps a single marker to a condition. `known: false` means the
     * backend did not recognise the code and returned it unchanged rather
     * than guessing.
     */
    plain?: {
      code: string;
      known: boolean;
      plain_name: string;
      measures: string | null;
      lead: string | null;
      lead_group: "limb" | "chest" | null;
      lead_group_note?: string;
      lead_site: string | null;
      statistic: string | null;
    };
  }[];
  markers_note?: string;
  occlusion_note?: string;
  flags: { out_of_distribution: boolean; n_markers_clipped: number };
  disclaimer: string;
  elapsed_ms?: number;
  /** Which process answered. "cold" is the fallback, and it is shown, not hidden. */
  path?: "warm" | "cold";
  path_note?: string;
};

/** artifacts/cohort/ptbxl_screening.json, served by /api/screening/cohort. */
export type CohortPatient = {
  ecg_id: number;
  patient_id: number;
  fold: number;
  age: number | null;
  sex: "female" | "male";
  /** P(NORM) — the sealed scale. Reconciles with calibration.json. */
  p_positive: number;
  /** P(abnormal) = 1 - p_positive. This is what a clinician reads. */
  p_abnormal: number;
  sealed_tier: "low" | "medium" | "high";
  clinical_tier: "low" | "medium" | "high";
  confidence: number;
  answered: boolean;
  /** Ground truth. View 1 and view 2 must not show this before the Reveal. */
  truth_abnormal: boolean;
  superclasses: string;
  /** 250 points of lead II in mV. Absent when the route is called traces=false. */
  trace_mv?: number[];
};

export type ScreeningCohort = {
  ready: true;
  arm: string;
  dataset: string;
  model: string;
  model_auroc: number;
  seed: number;
  n_patients: number;
  cohort_construction: {
    prevalence: number;
    prevalence_source: string;
    source_prevalence: number;
    patient_disjoint: boolean;
    statement: string;
  };
  orientation: {
    positive_class: string;
    positive_class_is_healthy: boolean;
    p_abnormal: string;
    note: string;
  };
  risk_tiers: { low: number; high: number; defined_on: string };
  abstention: {
    sealed_target_coverage: number;
    confidence: string;
    threshold: number;
    achieved_coverage_full_test_set: number;
    n_declined_in_cohort: number;
    statement: string;
  };
  honesty: { not_the_best_model: string; not_a_screening_population: string };
  trace: {
    lead: string;
    n_points: number;
    units: string;
    source_hz: number;
    decimation_stride: number;
    note: string;
    omitted?: boolean;
  };
  orderings: {
    by_model: number[];
    by_model_including_declined: number[];
    by_age: number[];
    random: number[];
  };
  reveal_at_capacity: {
    capacity: number;
    platform: number;
    platform_including_declined: number;
    age_alone: number;
    random: number;
    note: string;
  };
  patients: CohortPatient[];
};

/** artifacts/results/early_detection.json, served by /api/early. */
export type EarlyModel = {
  name: string;
  mean_auroc_across_folds: number;
  auroc_per_fold: (number | null)[];
  pooled_auroc: number | null;
  pooled_auroc_lo: number | null;
  pooled_auroc_hi: number | null;
};

export type EarlyDetection = {
  ready: true;
  arm: string;
  dataset: string;
  seed: number;
  sealed: false;
  provenance: string;
  reporting_rule: string;
  staging: {
    task: string;
    sealed: false;
    n_records: number;
    n_patients: number;
    n_early: number;
    n_late: number;
    exclusions: {
      no_staging_recorded: number;
      staging_unknown: number;
      statement: string;
    };
    age_control: {
      median_age_early: number;
      median_age_late: number;
      mean_age_early_excluding_sentinel: number;
      mean_age_late_excluding_sentinel: number;
      n_age_sentinel_in_cohort: number;
      statement: string;
    };
    models: EarlyModel[];
  };
  lead_time: {
    task: string;
    sealed: false;
    n_converters: number;
    n_stable: number;
    median_lead_days: number;
    n_lead_beyond_180_days: number;
    model: {
      name: string;
      auroc: number;
      auroc_lo: number | null;
      auroc_hi: number | null;
      scores: string;
    };
    age_only: { auroc: number };
    age_plus_model: {
      auroc: number;
      model_coefficient_lo: number;
      model_coefficient_hi: number;
      includes_zero: boolean;
    };
    verdict: "explained_by_age" | "adds_over_age";
    statement: string;
  };
};
