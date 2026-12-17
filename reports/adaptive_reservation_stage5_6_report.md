# Stage 5.6 — Proactive Mid-Flight Conflict Resolution (`E8_proactive_yield`) Report

**Configuration**: 6 UAVs, 16 Tasks, 1 Charging Base, 500m × 500m arena, 30 matched held-out test seeds (`2000000`–`2000029`), RNG-controlled.  
**Data**: `results/adaptive_reservation_stage5_6/{episodes.csv, summary.csv, statistical_comparisons.csv}`

---

## 1. 30-Seed RNG-Controlled Summary
| Scenario | Variant | Weighted Completion (%) | Duplicate Rate (%) | Duplicate Aborts / ep | Yields | Bytes / UAV / min |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **S0_nominal** | `E0_baseline` | $97.50\%$ | $3.96\%$ | $0.70$ | $17.4$ | **30,007** |
| **S0_nominal** | `E6_full_proposed` | $98.34\%$ | $12.76\%$ | $2.40$ | $16.9$ | $31,086$ |
| **S0_nominal** | `E7_corrected` | $98.34\%$ | $12.76\%$ | $2.40$ | $16.9$ | $31,086$ |
| **S0_nominal** | `E8_proactive_yield` | **98.34%** | **1.27%** | **0.23** | $16.9$ | $31,086$ |
| **S4_combined_stress** | `E0_baseline` | **92.47%** | **3.91%** | **0.67** | $15.5$ | $22,141$ |
| **S4_combined_stress** | `E6_full_proposed` | $92.01\%$ | $13.76\%$ | $2.67$ | $12.9$ | $21,759$ |
| **S4_combined_stress** | `E7_corrected` | $91.78\%$ | $15.85\%$ | $3.10$ | **12.6** | **21,320** |
| **S4_combined_stress** | `E8_proactive_yield` | $91.78\%$ | **4.52%** | **0.90** | **12.6** | **21,320** |

---

## 2. Paired Statistical Conclusions (`E8_proactive_yield` vs. `E7_corrected` & `E0_baseline`)
- **S0_nominal**:
  - `duplicate_rate`: `E8` (**1.27%**) vs. `E7` (**12.76%**) → **−11.49 pp** ($p = 4.0 \times 10^{-6}$); vs. `E0` (**3.96%**) → **−2.69 pp** ($p = 0.017$).
  - `weighted_completion_rate`: **98.34%** (identical to `E7`, $p = 1.000$).
- **S4_combined_stress**:
  - `duplicate_rate`: `E8` (**4.52%**) vs. `E7` (**15.85%**) → **−11.33 pp** ($p = 8.0 \times 10^{-6}$); vs. `E0` (**3.91%**) → **+0.61 pp** ($p = 0.968$, n.s.).
  - `weighted_completion_rate`: **91.78%** (identical to `E7`, $p = 1.000$).

---

## 3. Acceptance Criteria Assessment
1. **Reduces duplicate-related aborts under S4?** **Yes** (`3.10 → 0.90` aborts/ep, `15.85% → 4.52%`, $p = 8.0 \times 10^{-6}$).
2. **Maintains completion without degradation vs. E7?** **Yes** (exact parity: **91.78%** in S4, **98.34%** in S0).
3. **Preserves E0–E7 backward compatibility?** **Yes** (`proactive_yield_e8=False` by default; `tests/test_e8_proactive_yield.py` 2/2 passed).
