# Stage 5.1 — E7 Regression Audit & Transition Diagnosis

## 1. S0 Regression Root Cause
In `src/uav_allocation/coordination/protocol.py`:
- `l_min_eff` is gated on `loss_prob > 0.15` (inactive in S0 where `loss_prob = 0.05`).
- **Confirmed Implementation Bug**: `hyst_eff = self.cc.challenge_hysteresis * (1.0 + 2.0 * float(self.mc.loss_prob))` is **applied unconditionally** whenever `reliability_adaptive_e7` is `True`, shifting `hyst_eff` from `0.15` to `0.165` in S0.
- **Evidence**: On seeds `2000000`–`2000002` in S0, `E6` produces `yields = [24.0, 24.0, 11.0]` whereas `E7` produces `yields = [23.0, 21.0, 21.0]`.

## 2. E6 Backward-Compatibility Audit
When `reliability_adaptive_e7=False`, `E7` branches are completely bypassed and `E6` behavior is reproduced identically.

## 3. Root-Cause Classification
- **A. Confirmed Implementation Bug**: Unconditional challenge-threshold scaling in S0 (`protocol.py:_claim()`).
- **B. Confirmed Algorithmic Weakness**: Combining `adaptive_lease` + `confidence_weighted` in S4 increases yield/renewal churn (`63.3` yields in E6, `78.3` in E7 vs `15.5` in E0).
- **C. Minimal Corrective Experiment**: Gate `hyst_eff` behind `loss_prob > 0.15` so `E7` is strictly inactive in S0.

*Stopped after diagnostic report per instructions.*
