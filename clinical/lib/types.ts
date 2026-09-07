/**
 * The shapes the backend actually sends. Every field here exists in a payload
 * from backend/app/clinical.py or ml/src/infer_ptbxl.py -- nothing is
 * aspirational, because a type the server does not fill is how a screen ends
 * up rendering `undefined` as a probability.
 *
 * THE ONE RULE THIS FILE ENCODES. There is no `pNorm -> 1 - p` anywhere in
 * this app. Arm C's positive class is NORM, the HEALTHY class, and the risk
 * tier shipped backwards once already because a screen inverted a probability
 * itself. Every number below arrives pre-oriented: `p_abnormal` is the
 * clinical number, each condition's `p_present` is P(that condition), and the
 * NORM row is flagged `higher_is_reassuring` rather than being inverted.
 */

export type ConditionRow = {
  condition: string;
  p_present: number;
  means: string;
  higher_is_reassuring: boolean;
  sealed: boolean;
  model: string;
  auroc?: number | null;
  auroc_lo?: number | null;
  auroc_hi?: number | null;
  prevalence_test?: number | null;
  weakest_head?: boolean;
  best_classical?: { name: string; auroc: number } | null;
};

export type Conditions = {
  rows: ConditionRow[];
  independent: boolean;
  sums_to_one: boolean;
  reporting_rule: string;
  four_are_not_sealed: string;
  circuit_evaluations: number;
  cost_note: string;
  simulator_disclosure: string;
};

export type MarkerRow = {
  marker: string;
  z: number;
  train_percentile: number;
  occlusion_delta_p_abnormal: number;
};

export type Escalation = {
  rung_reached: number;
  rung_name: string;
  why: string;
  confidence_screen: number;
  confidence_full_model: number;
  live_only_conditions_fired: string[];
  n_features_clipped: number;
  out_of_distribution_cut: number | null;
  clipping_note: string | null;
  cohort_share_at_this_rung: number | null;
  cohort_accuracy_at_this_rung: number | null;
  the_null: {
    question: string;
    rung_1_accuracy: number;
    rung_2_accuracy_on_the_same_records: number;
    accuracy_gain: number;
    the_ladder_buys: string;
    statement: string;
  };
  may_not_claim: string[];
  heading: string;
  heading_note: string;
};

export type IntakeEcho = {
  fields: {
    field: string;
    value: string | number | null;
    description: string;
    scored: boolean;
    note: string;
  }[];
  statement: string;
  ignored_fields: string[];
  ignored_note: string | null;
};

export type Workup = {
  ready: true;
  arm: string;
  model: string;
  positive_class: string;
  p_norm: number;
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
  flags: { out_of_distribution: boolean; n_markers_clipped: number };
  disclaimer: string;
  conditions?: Conditions;
  markers?: MarkerRow[];
  fold_spread?: {
    min: number;
    max: number;
    per_fold: number[];
    disagreement: number;
  };
  timings_ms?: Record<string, number>;
  timings_note?: string;
  escalation?: Escalation;
  intake_echo?: IntakeEcho;
  elapsed_ms?: number;
  path?: "warm" | "cold";
  path_note?: string;
  upload?: {
    header: string;
    signal: string;
    filename_ecg_id: string | null;
    recognised_as_ptbxl_record: boolean;
    note: string;
  };
};

export type Refused = { ready: false; refused?: string; needs?: string };

export type WorkupResponse = Workup | Refused;

export type LiveRecords = {
  ready: true;
  n: number;
  records: { ecg_id: string; held_out_fold: number }[];
  note: string;
};

/** The stage events /api/clinical/stream emits, in the order it emits them. */
export type StageEvent =
  | { event: "start"; ecg_id: number; note: string }
  | {
      event: "stage";
      stage: string;
      title: string;
      detail: string;
      ms: number;
      measured_after_completion: boolean;
    }
  | {
      event: "totals";
      inference_ms: number;
      round_trip_ms: number;
      path: string;
      path_note?: string;
      circuit_evaluations: number;
    }
  | { event: "refused"; refused: string; round_trip_ms: number }
  | { event: "done"; payload: WorkupResponse };
