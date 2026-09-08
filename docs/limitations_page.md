# Limitations (user-facing)

This text appears on Screen 8 of the application. Keep it honest and keep it short.

Sigil is a research prototype for designing biomarker panels. It is not a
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
- Every result on this platform was produced in exact simulation. We did run the
  kernel circuit itself on a real IBM quantum computer (ibm_fez, job
  dafoa4d1ierc738nkpfg) to confirm it behaves the same way on hardware, and it agreed
  with the simulator to within the machine's own noise — a mean difference of 0.0153
  against shot noise of 0.0156. That run covered 8 recordings, had no labels and
  produced no score, so no number reported anywhere here came off a quantum computer.
- We report efficiency as runtime and as the number of quantum circuit evaluations.
  We do not report energy consumption in kWh, because we did not measure it.
- We make no claim of quantum advantage. See the scoreboard for the measured
  difference and its confidence interval.
