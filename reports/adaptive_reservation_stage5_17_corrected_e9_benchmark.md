# Stage 5.17 — Corrected E9 Actual-Mobility 30-Seed Benchmark Report

**Configuration**: 6 UAVs, 16 Tasks, 1 Charging Base, 500m × 500m arena, 30 matched held-out test seeds (`2000000`–`2000029`), RNG-controlled (180 episodes).  
**Data**: `results/adaptive_reservation_stage5_17/{episodes.csv, summary.csv, statistical_comparisons.csv, configuration_manifest.json}`

---

## 1. Summary Results (30 Seeds per Variant & Scenario)
| Scenario | Variant | Weighted Completion (%) | Duplicate Rate (%) | Aborts / ep | Yields | Energy / Task (J) | Bytes / UAV / min |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **S0_nominal** | `E0_baseline` | $97.50\%$ | **3.96%** | **0.70** | $17.4$ | $7.30$ | **30,007** |
| **S0_nominal** | `E7_corrected` | $98.34\%$ | $12.76\%$ | $2.40$ | **16.9** | $7.31$ | $31,086$ |
| **S0_nominal** | `E9_mobility_aware` | **98.44%** | $14.21\%$ | $2.77$ | $18.1$ | **7.30** | $31,058$ |
| **S4_combined_stress** | `E0_baseline` | **92.47%** | **3.91%** | **0.67** | $15.5$ | **7.63** | $22,141$ |
| **S4_combined_stress** | `E7_corrected` | $91.78\%$ | $15.85\%$ | $3.10$ | **12.6** | $7.90$ | **21,320** |
| **S4_combined_stress** | `E9_mobility_aware` | $92.09\%$ | $14.86\%$ | $2.87$ | $13.3$ | $7.85$ | $21,671$ |

---

## 2. Paired Statistical Comparisons (`E9` vs. `E7` & `E0`)
- **S0_nominal**: `E9` vs. `E7`: completion **+0.10 pp** ($p = 0.317$), duplicate rate **+1.45 pp** ($p = 0.310$), energy/task **−0.006 J** ($p = 0.929$).
- **S4_combined_stress**: `E9` vs. `E7`: completion **+0.31 pp** ($p = 0.779$), duplicate rate **−0.99 pp** ($p = 0.285$), energy/task **−0.053 J** ($p = 0.594$).

---

## 3. Final Verdict: **C — No meaningful improvement**
- Fixing the Stage 5.14 placeholder bug completely eliminated the Stage 5.13 energy/completion regression.
- However, actual-mobility `E9` shows **no statistically significant operational benefit** over `E7_corrected` ($p > 0.28$ across all metrics in S0 and S4), and `E0_baseline` retains the lowest duplicate rate (**3.91%–3.96%**).
- **Recommendation**: Retain `E7_corrected` (or `E0_baseline` / `E4_confidence_weighted`) as the primary protocol rather than adding `E9` complexity.
