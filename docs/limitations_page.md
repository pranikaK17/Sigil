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
- Quantum components ran entirely in exact simulation. We attempted a run on real
  quantum hardware and did not complete it — no access token was available. The
  circuit we simulate is the same circuit that would be submitted, unmodified, but
  we have not run it on a device and we do not report any hardware figures.
- We report efficiency as runtime and as the number of quantum circuit evaluations.
  We do not report energy consumption in kWh, because we did not measure it.
- We make no claim of quantum advantage. See the scoreboard for the measured
  difference and its confidence interval.
