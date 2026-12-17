# Stage 5.14 — E9 Regression Root-Cause Analysis & Switching-Cost Design

## 1. Data & Metric Integrity Audit
- Verified **180 episodes** in `results/adaptive_reservation_stage5_13/episodes.csv` (3 variants × 2 scenarios × 30 matched seeds `2000000`–`2000029`, **0 missing or duplicate rows**).
- Saved paired seed-level differences in `results/adaptive_reservation_stage5_14/seed_level_comparisons.csv`.

## 2. Proven Root Cause of E9 Regression
Inspecting `src/uav_allocation/coordination/protocol.py:request()` (lines 136–144):
```python
if self.cc.mobility_aware_e9:
    j_val = compute_mobility_cost(
        remaining_eta=10.0,
        estimated_energy_cost=5.0,
        deadline=float(info.deadline),
        evaluation_step=t,
        capacity=100.0,
    )
```
- **Proven Cause**: `remaining_eta=10.0` and `estimated_energy_cost=5.0` were **constant placeholders**, not the UAV's actual distance/ETA/energy.
- Because `remaining_eta` and `estimated_energy_cost` were identical across all UAVs, `j_stamped` varied **only** with `deadline - t` (the request step `t`), causing arbitration to favor **earlier** requests over **closer/lower-energy** UAVs—explaining the **+0.43 J/task** energy regression ($p = 0.00044$) and **+2.91 pp** duplicate-rate increase ($p = 0.022$) in S0.

## 3. Switching-Cost Mathematical Design (Design Only — Not Implemented)
$$J_{\text{switch}}(i,t) = J_{\text{new}}(i,t) + \lambda_d C_{\text{abandoned\_dist}} + \lambda_e C_{\text{abandoned\_energy}} + \lambda_c C_{\text{coord}}$$
- **Requirement**: Both `J_new` (actual `eta` and `e_travel` from `FeasibilityChecker`) and `C_abandoned` must be stamped immutably into `Reservation` so replicas arbitrate symmetrically.

## 4. Recommended Next Stage
1. Wire actual per-UAV `eta` and `e_travel` into `CoordinationLayer.request()` (replacing the `10.0` / `5.0` constants) before any future E9/E10 evaluation.
2. Add switching-cost hysteresis only after validating actual-ETA E9.

*Analysis complete. No algorithm code was modified.*
