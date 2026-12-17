# Stage 5.23.1 — Statistical Methodology Clarification

## 1. Effect Size Definition: Paired-Samples Cohen's $d_z$
The reported effect size is paired-samples Cohen's $d_z$:
\[
d_z = \frac{\overline{D}}{s_D}
\]
where $D_i = X_{\mathrm{variant}, i} - X_{\mathrm{baseline}, i}$ is the paired seed-level difference and $s_D$ is the sample standard deviation (`ddof=1`).

## 2. Holm-Bonferroni Correction Family
All 15 primary and CBF-QP hypotheses in `statistical_comparisons.csv` were corrected together as a single conservative family ($m=15$). Packet-loss sweep and scalability are descriptive secondary evaluations.

## 3. Bootstrap Stability
Tested on `E0` vs `E7_corrected` (`S4_combined_stress`, `duplicate_rate`, 30 seeds) with fixed RNG seed `42`:
- `n_boot=2,000`: `[0.088162, 0.151273]`
- `n_boot=10,000`: `[0.087236, 0.151671]`
- `n_boot=20,000`: `[0.086724, 0.152097]`
Limits vary by $< 0.0015$, never cross zero, and leave all substantive conclusions unchanged.
