# Stage 5.23 — Statistical Validation Audit

## 1. Methodology
- **Statistical Unit:** Seed-level matched pairs (30 seeds `2000000–2000029` for S0/S4 comparisons; 10 seeds for CBF and scalability).
- **Paired Tests:** Two-sided Wilcoxon signed-rank test on paired seed differences, with 2,000-sample paired bootstrap 95% confidence intervals, Cohen's $d$, and Holm-Bonferroni multiple-comparison correction (`statistical_comparisons.csv`).

## 2. Key Findings
- **Weighted Task Completion (E4, E7, E9 vs. E0):** All observed differences under S0 and S4 are **not statistically significant** (`holm_p >= 0.6777`). Nonsignificance is **not** interpreted as equivalence.
- **Aggregate Duplicate-Event Rate (E4, E7, E9 vs. E0):** E4, E7, and E9 all exhibit **statistically significantly higher** aggregate duplicate-event rates than `E0_baseline` under both S0 and S4 (`holm_p <= 0.000559`, Cohen's $d \in [0.9976, 1.2964]$).
- **CBF-QP (10 seeds, S4):** Differences in completion (`-0.54 pp`, `holm_p=1.0`), duplicate-event rate (`+0.25 pp`, `holm_p=1.0`), and energy/task (`+0.48 J`, `holm_p=1.0`) are not statistically significant.
- **Scalability (10 seeds, S4):** Preliminary evidence across 4 fleet/task scales (`6u_16t` to `16u_48t`); no inferential scaling-law claim is made.
