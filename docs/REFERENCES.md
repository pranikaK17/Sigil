# References

**Every entry here must be checked before it ships.** Open the DOI, confirm the
authors, title, venue and year, then tick it. An unverifiable citation is worse
than no citation — it is the one thing a judge can disprove from their phone.

Status legend: `[ ]` not yet opened · `[x]` opened and confirmed.

## Verification status

| | Reference | Why it is here |
|---|---|---|
| `[ ]` | **Huang, H.-Y., Broughton, M., Mohseni, M., et al. (2021).** *Power of data in quantum machine learning.* Nature Communications 12, 2631. doi:10.1038/s41467-021-22539-9 | **The core citation.** The projected quantum kernel we implement comes from this paper. Its absence was the single biggest gap in the repo. |
| `[ ]` | **Havlíček, V., Córcoles, A. D., Temme, K., et al. (2019).** *Supervised learning with quantum-enhanced feature spaces.* Nature 567, 209–212. doi:10.1038/s41586-019-0980-2 | The quantum kernel method our fixed kernel descends from. |
| `[ ]` | **Thanasilp, S., Wang, S., Cerezo, M., Holmes, Z. (2024).** *Exponential concentration in quantum kernel methods.* Nature Communications 15, 5200. doi:10.1038/s41467-024-49287-w | The failure mode our concentration check tests for. We report 24 of 36 projection dimensions active precisely because of this. |
| `[ ]` | **McClean, J. R., Boixo, S., Smelyanskiy, V. N., et al. (2018).** *Barren plateaus in quantum neural network training landscapes.* Nature Communications 9, 4812. doi:10.1038/s41467-018-07090-4 | Why the VQC and trainable-kernel arms are shallow, and why SPSA gains little. |
| `[ ]` | **Cerezo, M., Arrasmith, A., Babbush, R., et al. (2021).** *Variational quantum algorithms.* Nature Reviews Physics 3, 625–644. doi:10.1038/s42254-021-00348-9 | Framing for the VQC arm. |
| `[ ]` | **Spall, J. C. (1992).** *Multivariate stochastic approximation using a simultaneous perturbation gradient approximation.* IEEE Transactions on Automatic Control 37(3), 332–341. | The optimiser used for kernel-target alignment and the VQC. |
| `[ ]` | **Lundberg, S. M., Lee, S.-I. (2017).** *A unified approach to interpreting model predictions.* NeurIPS 30. | `artifacts/shap/`. Note our **live** per-marker numbers are occlusion, not SHAP. |
| `[ ]` | **Glover, F., Kochenberger, G., Du, Y. (2019).** *A tutorial on formulating and using QUBO models.* arXiv:1811.11538. | The formulation of our marker-selection objective. |
| `[ ]` | **Markowitz, H. (1952).** *Portfolio Selection.* The Journal of Finance 7(1), 77–91. doi:10.2307/2975974 | The actual lineage of our diversity objective — choose assets whose errors are uncorrelated. This is the citation that makes the pitch line legitimate rather than a metaphor. |
| `[ ]` | **Chow, C. K. (1970).** *On optimum recognition error and reject tradeoff.* IEEE Transactions on Information Theory 16(1), 41–46. | The abstention mechanism: a classifier that may decline to answer. |
| `[ ]` | **Zadrozny, B., Elkan, C. (2002).** *Transforming classifier scores into accurate multiclass probability estimates.* KDD. | Isotonic calibration, used in `ml/src/calibrate.py`. |
| `[ ]` | **Platt, J. (1999).** *Probabilistic outputs for support vector machines.* Advances in Large Margin Classifiers. | The sigmoid inside `SVC(probability=True)`. |

## Datasets — attribution is a licence obligation, not a courtesy

All three datasets are CC BY 4.0, which **requires** attribution.

| | Reference | Arm |
|---|---|---|
| `[x]` | **Fiorini, S. (2016).** *gene expression cancer RNA-Seq* [Dataset]. UCI Machine Learning Repository. doi:10.24432/C5R88H | A — verified against the live UCI page 2026-09-03; see `docs/data_card.md` |
| `[ ]` | **Sakar, C. O., Serbes, G., Gunduz, A., et al. (2019).** *A comparative analysis of speech signal processing algorithms for Parkinson's disease classification and the use of the tunable Q-factor wavelet transform.* Applied Soft Computing 74, 255–263. doi:10.1016/j.asoc.2018.10.022 | B |
| `[ ]` | **Wagner, P., Strodthoff, N., Bousseljot, R.-D., et al. (2020).** *PTB-XL, a large publicly available electrocardiography dataset.* Scientific Data 7, 154. doi:10.1038/s41597-020-0495-6 | C |
| `[ ]` | **Goldberger, A. L., Amaral, L. A. N., Glass, L., et al. (2000).** *PhysioNet: components of a new research resource for complex physiologic signals.* Circulation 101(23), e215–e220. | C — PhysioNet asks to be cited alongside any dataset it hosts |

## An unverified claim we must not repeat

`docs/EVALUATION.md` refers to a 2025 systematic review in *npj Digital
Medicine* said to have screened 4,915 papers and found no consistent evidence of
quantum utility in digital health. It was flagged "verify this citation before
quoting it" when written and **that has never been done**.

Until someone opens it and confirms the authors, title and numbers, it does not
go on a slide, in the deck, or in any user-facing text. The underlying position
— that quantum machine learning has not been shown to reliably outperform
classical machine learning on clinical data — is one we can state from **our own
measurements**, which is a stronger footing than an uncited statistic:

> On the arm that carries our comparison, the quantum model ranks 3rd of 9 and
> is beaten by PCA-12 with an RBF SVM by 7.5x the sealed margin.

That sentence needs no citation. Use it instead.
