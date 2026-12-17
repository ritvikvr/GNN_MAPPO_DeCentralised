# Stage 5.19 — Robustness, Scalability & Research Contribution Validation

## 1. Stage 5.18 Evidence Gap Closure (`E4` vs. `E0`, 30 Seeds)
- **S0_nominal**: `E4_confidence_weighted` vs. `E0_baseline`: **+0.95 pp** ($p = 0.0753$), `E4` energy/task = **7.34 J**.
- **S4_combined_stress**: `E4_confidence_weighted` vs. `E0_baseline`: **−0.46 pp** ($p = 0.6292$), `E4` energy/task = **7.99 J**.

## 2. Scalability Evaluation (10 Matched Seeds `2000000`–`2000009`, S4 Combined Stress)
*Source*: `results/adaptive_reservation_stage5_19/scalability_summary.csv`

| Scale | Variant | Weighted Completion (%) | Duplicate Rate (%) | Energy / Task (J) | Bytes / UAV / min | Wall Time (s/ep) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **6u / 16t** | `E0_baseline` | **94.35%** | **4.56%** | **7.38** | $22,817$ | $0.86$ |
| **6u / 16t** | `E4_confidence_weighted` | $93.90\%$ | $14.52\%$ | $7.85$ | **22,130** | **0.81** |
| **8u / 24t** | `E0_baseline` | **79.65%** | **3.51%** | **9.11** | **32,617** | $1.07$ |
| **8u / 24t** | `E4_confidence_weighted` | $78.50\%$ | $14.93\%$ | $9.15$ | $32,680$ | **1.00** |
| **12u / 32t** | `E0_baseline` | **77.48%** | **15.74%** | **10.46** | **40,593** | $1.85$ |
| **12u / 32t** | `E4_confidence_weighted` | $75.86\%$ | $26.03\%$ | $11.14$ | $42,465$ | **1.76** |
| **16u / 48t** | `E0_baseline` | **75.02%** | **12.20%** | **10.36** | **53,311** | **2.84** |
| **16u / 48t** | `E4_confidence_weighted` | $74.14\%$ | $23.56\%$ | $10.75$ | $53,516$ | $3.20$ |

## 3. Architecture & CBF-QP Integration Audit
- **GATv2-MAPPO**: Heterogeneous graph (`UAV`, `TASK`, `BASE`; `UU`, `UT`, `UB` edges), reliability-biased `DenseGATv2`, CTDE `CentralizedCritic`, 4 policy heads.
- **CBF-QP & Wind-Aware Energy**: Both `CBFSafetyFilter.filter_velocity()` (pre-integration $p_i(t+\Delta t) = p_i(t) + u_{\text{safe}}\Delta t$) and wind-aware `FeasibilityChecker.check()` are **fully integrated** into `UAVTaskEnv` (`simulator.py`).
- **Consistency Guarantee**: **Eventual reservation consistency** upon reconnection (not instantaneous global mutual exclusion during partitions).
