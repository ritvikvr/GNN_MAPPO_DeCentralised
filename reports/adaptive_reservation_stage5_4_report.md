# Stage 5.4 — Full Corrected E7 Robustness Benchmark Report

**Configuration**: 6 UAVs, 16 Tasks, 1 Charging Base, 500m × 500m arena, 30 matched held-out test seeds (`2000000`–`2000029`), RNG-controlled (`random`, `numpy`, `torch` reset before each variant).  
**Data**: `results/adaptive_reservation_stage5_4/{episodes.csv, summary.csv, statistical_comparisons.csv, effective_config.json}`  
**Plot**: `results/adaptive_reservation_stage5_4/plots/stage5_4_comparison.{png,pdf}`

---

## 1. 30-Seed RNG-Controlled Summary
| Scenario | Variant | Weighted Completion (%) | Duplicate Rate (%) | Yields | Bytes / UAV / min |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **S0_nominal** | `E0_baseline` | $97.50\%$ | **3.96%** | $17.4$ | **30,007** |
| **S0_nominal** | `E4_confidence_weighted` | **98.44%** | $12.21\%$ | **16.8** | $31,297$ |
| **S0_nominal** | `E6_full_proposed` | $98.34\%$ | $12.76\%$ | $16.9$ | $31,086$ |
| **S0_nominal** | `E7_corrected` | $98.34\%$ | $12.76\%$ | $16.9$ | $31,086$ |
| **S4_combined_stress** | `E0_baseline` | **92.47%** | **3.91%** | $15.5$ | $22,141$ |
| **S4_combined_stress** | `E4_confidence_weighted` | $92.01\%$ | $13.76\%$ | $12.9$ | $21,760$ |
| **S4_combined_stress** | `E6_full_proposed` | $92.01\%$ | $13.76\%$ | $12.9$ | $21,759$ |
| **S4_combined_stress** | `E7_corrected` | $91.78\%$ | $15.85\%$ | **12.6** | **21,320** |

---

## 2. Paired Wilcoxon & Holm-Corrected Comparisons (`E7_corrected` vs. Baselines)
- **S0_nominal**:
  - `E7_corrected` vs. `E6_full_proposed`: **+0.00 pp** (`p = 1.000`, `holm_p = 1.000`) — **bit-for-bit identical**.
  - `E7_corrected` vs. `E0_baseline`: **+0.85 pp** (`95% CI [-0.14, +2.10] pp`, `holm_p = 0.423`).
- **S4_combined_stress**:
  - `E7_corrected` vs. `E0_baseline`: **−0.69 pp** (`95% CI [-3.12, +2.06] pp`, `holm_p = 0.867`).
  - `E7_corrected` vs. `E6_full_proposed`: **−0.23 pp** (`95% CI [-2.04, +1.58] pp`, `holm_p = 0.701`).

---

## 3. Conclusions
1. **Preserves S0 performance?** **Yes** — bit-for-bit identical to `E6` (**98.34%**) and +0.85 pp above `E0` (**97.50%**).
2. **Improves S4 completion?** Recovers from **74.60%** (uncorrected E7) to **91.78%**, matching `E0` (**92.47%**, no significant difference, `holm_p = 0.867`), though it does not exceed `E0`.
3. **Reduces duplicate execution?** No — `E0_baseline` maintains the lowest duplicate rate (**3.91%**) vs. `E7_corrected` (**15.85%**).
4. **Reduces reservation instability?** **Yes** — `E7_corrected` reduces S4 yields to **12.6** (vs. **15.5** for `E0`).
5. **Reasonable communication overhead?** **Yes** — **21,320 B/UAV/min** in S4 (slightly lower than `E0`'s **22,141**).
