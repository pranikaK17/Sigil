# Limitations (user-facing)

This text appears on Screen 8 of the application. Keep it honest and keep it short.

Egreen Quanta is a research prototype for designing biomarker panels. It is not a
diagnostic device and has not been clinically validated.

- The dataset contains patients who already have a diagnosis. This system performs
  tumour-type classification, not early detection. We address early detection through
  risk stratification — sorting people by risk cheaply enough to screen a healthy
  population — not by claiming earlier diagnosis than a clinician.
- Gene identifiers in this dataset are anonymised, so no biological interpretation
  of the selected markers is possible.
- Selected markers are influential in the model. They are not established causes of
  disease.
- The dataset is roughly balanced. Real screening populations are not. See the
  prevalence analysis on this screen for what that does to positive predictive value.
- Quantum components ran in simulation. One small job was validated on real hardware.
- We make no claim of quantum advantage. See the scoreboard for the measured
  difference and its confidence interval.
