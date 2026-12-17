# Stage 5 — E7 Reliability-Adaptive Reservation Evaluation Report

**Configuration**: 6 UAVs, 16 Tasks, 1 Charging Base, 500m × 500m arena, 30 matched held-out test seeds (`2000000`–`2000029`).  
**Raw Data**: `results/adaptive_reservation_stage5/e7_episodes.csv`

---

## 1. Implementation & Tests
- Added `reliability_adaptive_e7: bool = False` in `src/uav_allocation/config.py`.
- Implemented reliability-aware lease floor ($L_{\min,\text{eff}} = \max(L_{\min}, \lceil 2 D_{\max} + 2 \rceil)$ for $p_{\text{loss}} > 0.15$) and reliability-gated challenge threshold ($\delta_{\text{eff}} = \delta_{\text{hyst}}(1 + 2 p_{\text{loss}})$) in `src/uav_allocation/coordination/protocol.py`.
- **Tests**: `PYTHONPATH=src pytest tests/` → **64 passed, 0 failed** (including `tests/test_e7_reliability_adaptive.py`).

---

## 2. 30-Seed Experimental Results (Honest Negative Result)
| Scenario | Variant | Weighted Completion (%) | Duplicate Rate (%) | Yields | Bytes / UAV / min |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **S0_nominal** | `E0_baseline` | **97.53%** | **6.13%** | $16.0$ | $30,093$ |
| **S0_nominal** | `E6_full_proposed` | $97.40\%$ | $22.37\%$ | $17.7$ | **7,919** |
| **S0_nominal** | `E7_reliability_adaptive` | $85.55\%$ | $22.47\%$ | $83.5$ | $34,275$ |
| **S4_combined_stress** | `E0_baseline` | **92.47%** | **3.91%** | $15.5$ | $22,141$ |
| **S4_combined_stress** | `E6_full_proposed` | $77.66\%$ | $31.08\%$ | $63.3$ | **12,591** |
| **S4_combined_stress** | `E7_reliability_adaptive` | $74.60\%$ | $30.17\%$ | $78.3$ | $26,386$ |

### Paired Wilcoxon Comparisons
- **S0**: `E7` vs. `E0`: **−11.98 pp** ($p = 2.52 \times 10^{-5}$); `E7` vs. `E6`: **−11.85 pp** ($p = 2.06 \times 10^{-5}$).
- **S4**: `E7` vs. `E0`: **−17.87 pp** ($p = 5.32 \times 10^{-6}$); `E7` vs. `E6`: **−3.06 pp** ($p = 0.4645$, n.s.).

---

## 3. Acceptance Criteria & Conclusions
- **Acceptance Criteria**: `E7` **does not** recover S4 completion toward `E0` (**74.60% vs. 92.47%**) and **degrades S0** (**85.55% vs. 97.53%**), with higher yields (`83.5` in S0, `78.3` in S4).
- **Conclusion**: Increasing the lease floor and challenge threshold heuristically does not resolve the underlying `adaptive_lease + confidence_weighted` yield-churn interaction; `E0_baseline` and `E4_confidence_weighted` (alone) remain the strongest operating points on the 6-UAV / 16-Task benchmark.
