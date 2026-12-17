# Stage 5.18 — Reservation Protocol Baseline Selection, Ablation & Research Contribution Audit

## 1. Reproducibility & Compatibility Audit
- **Stage 5.4** (`results/adaptive_reservation_stage5_4/`) and **Stage 5.17** (`results/adaptive_reservation_stage5_17/`) share identical environment (`6 UAVs, 16 Tasks, 1 Base, 500m × 500m`), identical 30 seeds (`2000000`–`2000029`), identical RNG reset (`seed=0`), and produce **identical** `E0_baseline` and `E7_corrected` numbers.
- Therefore, `E4_confidence_weighted` from Stage 5.4 is **directly comparable** to `E0`, `E7`, and `E9` in Stage 5.17.

## 2. Directly Comparable 30-Seed Summary (S0 & S4)
| Scenario | Variant | Weighted Completion (%) | Duplicate Rate (%) | Yields | Energy / Task (J) | Bytes / UAV / min |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **S0_nominal** | `E0_baseline` | $97.50\%$ | **3.96%** | $17.4$ | $7.30$ | **30,007** |
| **S0_nominal** | `E4_confidence_weighted` | **98.44%** | $12.21\%$ | **16.8** | — | $31,297$ |
| **S0_nominal** | `E7_corrected` | $98.34\%$ | $12.76\%$ | $16.9$ | $7.31$ | $31,086$ |
| **S0_nominal** | `E9_mobility_aware` | **98.44%** | $14.21\%$ | $18.1$ | **7.30** | $31,058$ |
| **S4_combined_stress** | `E0_baseline` | **92.47%** | **3.91%** | $15.5$ | **7.63** | $22,141$ |
| **S4_combined_stress** | `E4_confidence_weighted` | $92.01\%$ | $13.76\%$ | $12.9$ | — | $21,760$ |
| **S4_combined_stress** | `E7_corrected` | $91.78\%$ | $15.85\%$ | **12.6** | $7.90$ | **21,320** |
| **S4_combined_stress** | `E9_mobility_aware` | $92.09\%$ | $14.86\%$ | $13.3$ | $7.85$ | $21,671$ |

## 3. Final Research Decision
1. **Best completion-vs-coordination trade-off**: **`E0_baseline`** in S4 (**92.47%** comp, **3.91%** dup) and **`E4_confidence_weighted`** in S0 (**98.44%** comp).
2. **Does E4 improve over E0?** Numerically **+0.94 pp** in S0, **−0.46 pp** in S4 (not statistically significant).
3. **Does E7 justify its higher duplicate rate?** Partially: it reduces S4 yields (`12.6` vs `15.5`) and bytes (`21,320` vs `22,141`), at the cost of higher duplicate aborts (`15.85%` vs `3.91%`).
4. **Does E9 provide reproducible operational benefit?** **No** ($p > 0.28$ vs `E7` across all metrics). **Freeze E9.**
5. **Classification**: **`Retain selected components`** — retain `E0_baseline` / `E4_confidence_weighted` + `E8_proactive_yield` diagnostic instrumentation + 8-step `yield_cooldown` + epoch fencing, and freeze `E9`.
6. **Strongest Defensible Contribution**: Reliability-biased heterogeneous GATv2-MAPPO coupled with fault-tolerant lease-based reservations (epoch fencing, heartbeat-timeout failure detection, 8-step yield cooldown, and eventual post-partition reconciliation) + wind-aware mission energy + pre-integration CBF-QP safety.

*Report complete. No code was modified.*
