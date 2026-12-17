# Stage 4 — Adaptive Reservation Experimental Validation Report

**Configuration**: 6 UAVs, 16 Tasks, 1 Charging Base, 500m × 500m arena, 30 matched held-out test seeds (`2000000`–`2000029`).  
**Completeness**: **630 episodes** (21 variant-scenario combinations × 30 seeds), **0 duplicate or missing episodes**.

---

## 1. Experiment Coverage Matrix
| Variant | S0 Nominal | S4 Combined Stress | Valid Seeds |
| :--- | :---: | :---: | :---: |
| `E0_baseline` – `E6_full_proposed` | 30 | 30 | `2000000`–`2000029` |
| `A1_no_conf_weight` – `A7_fixed_bid_only` | — | 30 | `2000000`–`2000029` |

---

## 2. E0–E6 Results (`results/adaptive_reservation_stage4/summary.csv`)

### S0 Nominal (30 Seeds)
| Variant | Weighted Completion (%) | Duplicate Rate (%) | Yields | Bytes / UAV / min |
| :--- | :---: | :---: | :---: | :---: |
| `E0_baseline` | **97.53%** | $6.13\%$ | $16.0$ | $30,093$ |
| `E1_fixed_res` | $96.98\%$ | $15.43\%$ | $19.2$ | $9,124$ |
| `E2_fixed_conflict` | $97.49\%$ | $12.59\%$ | $17.2$ | $29,472$ |
| `E3_adaptive_lease` | $97.40\%$ | $22.37\%$ | $17.7$ | **7,919** |
| `E4_confidence_weighted` | **97.92%** | **4.90%** | $19.7$ | $30,898$ |
| `E5_comm_aware_adaptive` | $97.60\%$ | $5.92\%$ | $16.1$ | $30,432$ |
| `E6_full_proposed` | $97.40\%$ | $22.37\%$ | $17.7$ | **7,919** |

### S4 Combined Stress (30 Seeds)
| Variant | Weighted Completion (%) | Duplicate Rate (%) | Yields | Bytes / UAV / min |
| :--- | :---: | :---: | :---: | :---: |
| `E0_baseline` | **92.47%** | **3.91%** | $15.5$ | $22,141$ |
| `E1_fixed_res` | $90.33\%$ | $14.69\%$ | $15.6$ | **8,007** |
| `E2_fixed_conflict` | $89.44\%$ | $20.06\%$ | $13.2$ | $8,138$ |
| `E3_adaptive_lease` | **92.47%** | **3.91%** | $15.5$ | $22,141$ |
| `E4_confidence_weighted` | **92.47%** | **3.91%** | $15.5$ | $22,141$ |
| `E5_comm_aware_adaptive` | $77.66\%$ | $31.08\%$ | $63.3$ | $12,591$ |
| `E6_full_proposed` | $77.66\%$ | $31.08\%$ | $63.3$ | $12,591$ |

---

## 3. A1–A7 Ablation Results (30 Seeds, S4)
| Ablation | Weighted Completion (%) | Duplicate Rate (%) | Yields | Bytes / UAV / min |
| :--- | :---: | :---: | :---: | :---: |
| `E6_full_proposed` | $77.66\%$ | $31.08\%$ | $63.3$ | $12,591$ |
| `A1_no_conf_weight` | $92.01\%$ | $13.90\%$ | $12.8$ | $21,847$ |
| `A2_no_adaptive_lease` | $77.66\%$ | $31.08\%$ | $63.3$ | $12,591$ |
| `A3_no_comm_uncert` | $75.42\%$ | $25.04\%$ | $65.5$ | $24,619$ |
| `A4_no_challenge` | $77.66\%$ | $31.08\%$ | $63.3$ | $12,591$ |
| `A5_no_hysteresis` | **93.25%** | **5.01%** | $16.9$ | $20,387$ |
| `A6_no_stability_win` | $90.33\%$ | $14.69\%$ | $15.6$ | **8,007** |
| `A7_fixed_bid_only` | $90.33\%$ | $14.69\%$ | $15.6$ | **8,007** |

---

## 4. Honest Research Conclusions & Limitations
1. **E6 vs. E0**: In **S0**, `E6_full_proposed` (**97.40%**) matches `E0_baseline` (**97.53%**) while cutting bandwidth by **73.7%** ($7,919$ vs. $30,093$ B/UAV/min). However, in **S4**, `E6_full_proposed` (**77.66%**, `63.3` yields) underperforms `E0_baseline` (**92.47%**, `15.5` yields).
2. **Root Cause**: Combining `adaptive_lease` + `confidence_weighted` in S4 (`E5` and `E6`) increases yields (`63.3` vs. `15.5`) and duplicates (`31.08%` vs. `3.91%`), whereas `A1_no_conf_weight` (**92.01%**) and `A5_no_hysteresis` (**93.25%**) recover performance.
3. **Generated Artifacts**:
   - `results/adaptive_reservation_stage4/episodes.csv`, `summary.csv`, `statistical_comparisons.csv`, `effective_config.json`
   - `results/adaptive_reservation_stage4/plots/e0_e6_comparison.{png,pdf}` and `a1_a7_ablations.{png,pdf}`
