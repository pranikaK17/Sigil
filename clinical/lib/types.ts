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

/**
 * The plain-language description of one marker, welded on by
 * backend/app/plain.py. It says what the number MEASURES; it never says what
 * the number means clinically, because no artifact in this project measures
 * that mapping. `known: false` means the backend did not recognise the code
 * and returned it unchanged rather than guessing.
 */
export type MarkerPlain = {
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

export type MarkerRow = {
  marker: string;
  z: number;
  train_percentile: number;
  occlusion_delta_p_abnormal: number;
  plain?: MarkerPlain;
};

/**
 * Layer 1: the sentence a non-technical reader reads first. Derived by the
 * backend from `decision` and `clinical_tier` only. It sits BESIDE
 * `p_abnormal`, never instead of it -- hiding the number is how the sealed
 * and clinical tiers stopped being reconcilable with calibration.json.
 */
export type Headline = {
  key: "abstain" | "high_concern" | "indeterminate" | "low_concern";
  verdict: string;
  because: string;
  next: string;
  caveat: string;
  number_shown_beside_it: string;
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
  markers_note?: string;
  occlusion_note?: string;
  headline?: Headline;
  fold_spread?: {
    min: number;
    max: number;
    per_fold: number[];
    disagreement: number;
  };
  timings_ms?: Record<string, number>;
  timings_note?: string;
  escalation?: Escalation;
  model_comparison?: {
    rows: {
      name: string;
      family: "quantum" | "classical";
      is_this_model: boolean;
      p_abnormal: number | null;
      auroc: number | null;
    }[];
    best_auroc_model: string | null;
    note: string;
  };
  condition_next_steps?: {
    groups: {
      group: string;
      p_present: number | null;
      auroc: number | null;
      auroc_lo: number | null;
      auroc_hi: number | null;
      sealed: boolean;
      means: string | null;
    }[];
    caveat: string;
  } | null;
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

/**
 * The served vocabulary: /api/clinical/vocabulary. Layman explanations, the
 * classical/quantum split, and what a result does and does not mean.
 *
 * None of this copy may be written into clinical/ directly. It is served so
 * both apps say the same thing, and so ml/tests/test_clinical_app.py's scan
 * for unsupported claims checks it once at its source.
 */
export type ExplainEntry = {
  term: string;
  layman: string;
  /** The misreading, named. Usually the reader's first guess. */
  never: string | null;
};

export type PipelineStage = {
  n: number;
  kind: "classical" | "quantum";
  name: string;
  what: string;
  why_quantum?: string;
};

export type Pipeline = {
  note: string;
  stages: PipelineStage[];
  verdict: string;
  hardware: string;
};

export type ScreeningMeaning = {
  heading: string;
  what_it_is: string;
  what_it_is_not: string;
  where_the_argument_lives: string;
  honest_summary: string;
};

export type Vocabulary = {
  ready: true;
  explain: Record<string, ExplainEntry>;
  pipeline: Pipeline;
  screening_meaning: ScreeningMeaning;
  markers_note: string;
  occlusion_note: string;
  disclaimer: string;
};

/* ---------------------------------------------------------------------------
 * The replay arms (A gene expression, B Parkinson's voice).
 *
 * These REPLAY stored predictions. artifacts/inference/ holds a fitted bundle
 * for arm C only, so neither of these can score raw new input, and every
 * payload carries `replay_note` saying so. Arm A additionally carries
 * `saturated: true` -- it has no healthy controls and every model reaches
 * AUROC 1.000, so it is a control, not a screening result.
 * ------------------------------------------------------------------------- */

export type ReplayOverview = {
  ready: true;
  arm: string;
  route: string;
  title: string;
  label: string;
  task: string;
  saturated: boolean;
  orientation: { positive_class: string; probability_means: string };
  narrative: Record<string, string>;
  /** How this arm's answer must be worded. Arm A calls a class, not a risk. */
  wording: ReplayWording;
  headline: {
    best_model: string | null;
    best_auroc: number | null;
    quantum_model: string | null;
    quantum_auroc: number | null;
    dummy_auroc: number | null;
    n_models: number;
    panel_size: number | null;
  };
  replay_note: string;
};

/**
 * The one place an arm says what its probability means in words.
 *
 * Arm B's number is a chance of having Parkinson's. Arm A's is how strongly a
 * sample matches the breast-tissue group -- every sample there is already a
 * tumour, so wording it as a risk would be false. The backend ships the
 * wording so a screen cannot invent its own.
 */
export type ReplayWording = {
  kind: "risk_score" | "class_call";
  positive_name: string;
  negative_name: string;
  question: string;
  probability_label: string;
  not_a_risk_score: string | null;
};

export type ReplaySubjects = {
  ready: true;
  arm: string;
  model: string;
  n_total: number;
  subjects: { index: number; subject_id: string; held_out_fold: number }[];
  note: string;
};

export type ReplaySubject = {
  ready: true;
  arm: string;
  saturated: boolean;
  model: string;
  index: number;
  subject_id: string;
  held_out_fold: number;
  /** The recorded answer. Shown because this replays a scored test set. */
  true_label: number;
  true_label_name: string;
  p_disease: number;
  p_positive_class: number;
  sealed_tier: "low" | "medium" | "high";
  clinical_tier: "low_concern" | "indeterminate" | "high_concern";
  tier_cuts: { low: number; high: number };
  confidence: number;
  abstain_threshold: number | null;
  coverage_target: number | null;
  decision: "answer" | "abstain";
  model_comparison: {
    rows: {
      name: string;
      family: "quantum" | "classical";
      is_this_model: boolean;
      p_disease: number;
      auroc: number | null;
    }[];
    best_auroc_model: string | null;
  };
  wording: ReplayWording;
  replay_note: string;
  saturation_note: string | null;
};

/** /api/replay/pipeline — the stages this arm ran, with measured numbers. */
export type ReplayPipeline = {
  ready: true;
  arm: string;
  label: string;
  stages: {
    n: number;
    kind: "classical" | "quantum";
    name: string;
    what: string | null;
    why_quantum?: string;
    stat: string | null;
    stat_label: string | null;
    detail?: string | null;
    source: string;
  }[];
  n_quantum: number;
  n_total: number;
  note: string;
  /** These are scoring-run figures, not this-request figures. Say so. */
  measured_when: string;
  hardware: string;
};

/** /api/replay/input — the twelve values this subject's model actually read. */
export type ReplayInput = {
  ready: true;
  arm: string;
  index: number;
  subject_id: string;
  held_out_fold: number;
  n_screened: number;
  n_input: number;
  markers: {
    marker: string;
    value: number;
    train_percentile: number;
    train_median: number;
    measures: string | null;
    known: boolean;
  }[];
  note: string;
  /** False on arms whose answer is a class call rather than a risk score. */
  is_risk_score: boolean;
  scale_note: string;
};

export type ReplayPanel = {
  ready: true;
  arm: string;
  label: string;
  panel_size: number;
  n_candidates_screened: number;
  n_features_total: number | null;
  seed: number;
  stability_seeds: number;
  cross_fold_overlap: [number, number];
  shared_failure: {
    ours: [number, number];
    naive_top12: [number, number];
    ratio: number | null;
  };
  folds: {
    fold: number;
    selected: string[];
    stability_median: number;
    mean_pairwise_overlap: number;
    naive_top12_mean_overlap: number;
    refined_objective: number;
    greedy_reference_objective: number;
  }[];
  what_shared_failure_means: string;
  why_it_matters: string;
  honest_caveat: string;
};

export type Refused = { ready: false; refused?: string; needs?: string };

export type WorkupResponse = Workup | Refused;

/** /api/quantum/{fold} — the kernel diagnostics from the sealed scoring pass. */
export type Quantum = {
  ready: true;
  arm: string;
  fold: number;
  fold_stats: Record<string, number | string> | null;
  kernel_preview: number[][] | null;
};

export type Waveform = {
  ready: true;
  ecg_id: number;
  fs: number;
  n_samples: number;
  leads: string[];
  units: string;
  /** lead-major: traces[i] belongs to leads[i]. */
  traces: number[][];
  note: string;
};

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
      /** "classical" | "quantum", matching the pipeline card. Absent on the
       *  upload path, which rebuilds stages from timings alone. */
      kind?: "classical" | "quantum";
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
