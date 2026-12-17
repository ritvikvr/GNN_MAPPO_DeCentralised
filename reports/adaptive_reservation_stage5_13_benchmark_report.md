# Stage 5.13 — E9 Mobility-Aware Reservation Benchmark Report

**Configuration**: 6 UAVs, 16 Tasks, 1 Charging Base, 500m × 500m arena, 30 matched held-out test seeds (`2000000`–`2000029`), RNG-controlled (180 episodes).  
**Data**: `results/adaptive_reservation_stage5_13/{episodes.csv, summary.csv, statistical_comparisons.csv, configuration_manifest.json}`  
**Plots**: `results/adaptive_reservation_stage5_13/{completion_comparison, duplicate_breakdown, energy_comparison, communication_overhead}.png`

---

## 1. Summary Results (30 Seeds per Variant & Scenario)
| Scenario | Variant | Weighted Completion (%) | Duplicate Rate (%) | Aborts / ep | Yields | Energy / Task (J) | Bytes / UAV / min |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **S0_nominal** | `E0_baseline` | $97.50\%$ | **3.96%** | **0.70** | $17.4$ | **7.30** | **30,007** |
| **S0_nominal** | `E7_corrected` | **98.34%** | $12.76\%$ | $2.40$ | $16.9$ | $7.31$ | $31,086$ |
| **S0_nominal** | `E9_mobility_aware` | $97.38\%$ | $15.67\%$ | $3.03$ | **16.1** | $7.74$ | $31,256$ |
| **S4_combined_stress** | `E0_baseline` | **92.47%** | **3.91%** | **0.67** | $15.5$ | **7.63** | $22,141$ |
| **S4_combined_stress** | `E7_corrected` | $91.78\%$ | $15.85\%$ | $3.10$ | **12.6** | $7.90$ | **21,320** |
| **S4_combined_stress** | `E9_mobility_aware` | $90.04\%$ | $17.47\%$ | $3.37$ | $12.9$ | $8.08$ | $22,051$ |

---

## 2. Paired Statistical Comparisons (`E9` vs. `E7` & `E0`)
- **S0_nominal**:
  - `E9` vs. `E7`: completion **−0.97 pp** ($p = 0.123$), duplicate rate **+2.91 pp** ($p = 0.022$), energy/task **+0.43 J** ($p = 0.00044$).
  - `E9` vs. `E0`: completion **−0.12 pp** ($p = 0.919$), duplicate rate **+11.71 pp** ($p = 5 \times 10^{-6}$), energy/task **+0.43 J** ($p = 0.0016$).
- **S4_combined_stress**:
  - `E9` vs. `E7`: completion **−1.74 pp** ($p = 0.494$), duplicate rate **+1.62 pp** ($p = 0.275$), energy/task **+0.18 J** ($p = 0.339$).
  - `E9` vs. `E0`: completion **−2.44 pp** ($p = 0.135$), duplicate rate **+13.56 pp** ($p = 5 \times 10^{-6}$), energy/task **+0.45 J** ($p = 0.016$).

---

## 3. Final Verdict: **D — Regression**
- `E9_mobility_aware` degrades energy per task (**+0.43 to +0.45 J/task**, $p < 0.02$) and increases duplicate rate (**+11.71 to +13.56 pp** vs. `E0`, $p = 5 \times 10^{-6}$) without improving completion.
- **Recommendation for Stage 5.14**: Do **not** adopt `E9` as the default protocol; retain `E7_corrected` (with `E8_proactive_yield` diagnostic instrumentation) or `E0_baseline` / `E4_confidence_weighted`.
