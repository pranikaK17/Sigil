
export const mockDataset = {
  ready: true,
  dataset_id: "uci_401",
  task: "BRCA_vs_rest",
  n_samples: 801,
  n_features: 20531,
  n_folds: 5,
  seed: 42,
  quality: { imputed: 1204, clipped: 8331, dropped: 412 },
};

export const mockPanel = {
  fold: 0,
  n_input: 20531,
  n_screened: 300,
  n_selected: 12,
  selected_names: [
    "gene_4471","gene_9982","gene_331","gene_12004","gene_88","gene_15520",
    "gene_2091","gene_7734","gene_19003","gene_601","gene_11120","gene_4402",
  ],
  stability: {
    gene_4471: 20, gene_9982: 18, gene_331: 17, gene_12004: 16,
    gene_88: 15, gene_15520: 14, gene_2091: 13, gene_7734: 12,
    gene_19003: 11, gene_601: 9, gene_11120: 7, gene_4402: 5,
  } as Record<string, number>,
  naive_heatmap: null as number[][] | null,
  ours_heatmap: null as number[][] | null,
};

export const mockMetrics = {
  task: "BRCA_vs_rest",
  n_folds: 5,
  models: [
    { name: "dummy", family: "classical", auroc: 0.503, auroc_lo: 0.461, auroc_hi: 0.548 },
    { name: "logistic", family: "classical", auroc: 0.981, auroc_lo: 0.968, auroc_hi: 0.991 },
    { name: "linear_svm", family: "classical", auroc: 0.984, auroc_lo: 0.972, auroc_hi: 0.993 },
    { name: "rbf_svm", family: "classical", auroc: 0.987, auroc_lo: 0.976, auroc_hi: 0.995 },
    { name: "random_forest", family: "classical", auroc: 0.979, auroc_lo: 0.964, auroc_hi: 0.990 },
    { name: "pca12_rbf_svm", family: "classical", auroc: 0.972, auroc_lo: 0.955, auroc_hi: 0.986 },
    { name: "quantum_svm_fixed", family: "quantum", auroc: 0.983, auroc_lo: 0.969, auroc_hi: 0.993 },
    { name: "quantum_svm_trained", family: "quantum", auroc: 0.991, auroc_lo: 0.980, auroc_hi: 0.997 },
    { name: "vqc", family: "quantum", auroc: 0.958, auroc_lo: 0.934, auroc_hi: 0.977 },
  ],
  primary_comparison: {
    quantum: "quantum_svm_trained",
    classical: "rbf_svm",
    delta_auroc: 0.004,
    delta_lo: -0.018,
    delta_hi: 0.027,
    verdict: "no significant difference",
  },
};

export const mockSeal = {
  hash: "a3f5b1c8d2e47b90f1c2a8e6d4b3f7091c5e2a8d6b4f3c7e9a1d5b8f2c6e4a90",
  sealed_on: "2026-09-01",
  url: "https://github.com/egreen-quanta/releases/tag/seal",
};

export const mockQuantum = {
  ready: true, c: 0.2, gamma: 0.5, seconds: 6.2, n_qubits: 12,
  kernel_variance: 0.041,
  heatmap: null as number[][] | null,
  alignment_history: [0.31,0.38,0.44,0.49,0.53,0.56,0.59,0.61,0.63,0.64],
  bandwidth_sweep: { sweep: [
    { c: 0.05, auroc: 0.812 }, { c: 0.1, auroc: 0.923 },
    { c: 0.2, auroc: 0.988 }, { c: 0.4, auroc: 0.971 },
    { c: 0.7, auroc: 0.904 }, { c: 1.0, auroc: 0.847 }] },
};

export const mockRobustness = {
  noise: [
    { damage: 0.0, classical: 0.987, quantum: 0.991 },
    { damage: 0.05, classical: 0.961, quantum: 0.968 },
    { damage: 0.10, classical: 0.934, quantum: 0.945 },
    { damage: 0.20, classical: 0.871, quantum: 0.883 },
  ],
  prevalence: [
    { prevalence: 0.001, ppv: 0.083 },
    { prevalence: 0.01, ppv: 0.476 },
    { prevalence: 0.05, ppv: 0.821 },
    { prevalence: 0.20, ppv: 0.954 },
  ],
  dropout: [
    { marker: "gene_4471", auroc_without: 0.951, drop: 0.036 },
    { marker: "gene_9982", auroc_without: 0.968, drop: 0.019 },
  ],
  label_shuffle_auroc: 0.503,
};

export const mockPredict = {
  probability: 0.73,
  tier: "High",
  action: "Refer for confirmatory testing",
  confidence: "CONFIDENT",
  shap: [
    { marker: "gene_4471", value: 0.21 },
    { marker: "gene_9982", value: 0.14 },
    { marker: "gene_331", value: -0.08 },
    { marker: "gene_88", value: 0.05 },
  ],
};