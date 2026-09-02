# Limitations

Every claim the project makes must survive questioning. This file is the reference for what we may and may not say.

## What this is not

- **Not a diagnostic device.** Research and screening-design prototype.
- **Not clinically validated.** That requires a prospective trial, out of scope.
- **Not a claim of quantum advantage.** We measure; we do not assume.
- **Not a causal claim.** Selected markers are model-influential, not established causes.

## Known weaknesses

**Dataset is tumour-type classification, not early detection.** All patients are already diagnosed. We address early detection through risk stratification, not by claiming earlier diagnosis.

**Gene identifiers are anonymised.** No pathway or biological interpretation possible.

**Classical baselines already exceed 0.99.** Little headroom for demonstrating advantage. We compete on panel size, diversity, calibration, robustness and cost.

**Dataset is roughly balanced; real screening is not.** See the prevalence analysis for what that does to PPV.

**Quantum ran in simulation.** One small job validated on real hardware; job ID recorded.

**The seal proves the protocol did not change after results were seen. It does not prove no experiment was run before sealing.** Say this before a judge has to ask.

## Claims we may make

- We built a working hybrid platform covering all five official deliverables
- We benchmarked under a leakage-free protocol with confidence intervals and significance testing
- Our evaluation protocol is cryptographically verifiable
- Quantum-optimised marker selection produces measurably more diverse panels than naive selection
- We validated on real quantum hardware
- We measured runtime and energy cost

## Claims we may not make

- Quantum advantage, unless the interval excludes zero
- Exponential speedup
- Beats all classical methods
- Detects disease earlier than current clinical practice
- Selected markers cause disease

## The honest position

The published consensus is that quantum machine learning does not reliably outperform classical machine learning on clinical data. Most teams will claim otherwise. Reporting a null result under a committed protocol is a stronger position, because it is the only answer that survives a follow-up question.

Rehearse this until it sounds confident rather than apologetic:

> "Not significantly on this dataset. The interval includes zero, so we make no claim. That matches the published literature, and we can prove we didn't rig the test to say otherwise."
