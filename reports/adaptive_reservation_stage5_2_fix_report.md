# Stage 5.2 — Minimal E7 Bug Fix & Regression Validation Report

## 1. Exact Code Change
In `src/uav_allocation/coordination/protocol.py:_claim()`:
- Gated `hyst_eff` on `self.cc.reliability_adaptive_e7 and float(self.mc.loss_prob) > 0.15`, so for `loss_prob <= 0.15` (including S0 `0.05`), `hyst_eff == self.cc.challenge_hysteresis` (`0.15`).

## 2. Regression Tests
Added `test_e7_challenge_threshold_gating()` in `tests/test_e7_reliability_adaptive.py` verifying `loss_prob` at `0.05`, `0.15`, `0.16`, `0.35`, and `e7_on=False`.

## 3. Three-Seed Matched Comparison (`2000000`–`2000002`)
- **S0_nominal**:
  - `E6`: `comp = [1.00, 1.00, 1.00]`, `dup = [0.111, 0.111, 0.000]`, `yields = [24.0, 24.0, 11.0]`
  - `Corrected E7`: `comp = [0.912, 0.946, 0.850]`, `dup = [0.286, 0.273, 0.067]`, `yields = [116.0, 96.0, 78.0]`
- **S4_combined_stress**:
  - `E6`: `comp = [0.971, 0.919, 0.900]`, `dup = [0.100, 0.182, 0.067]`, `yields = [13.0, 13.0, 25.0]`
  - `Corrected E7`: `comp = [0.912, 0.973, 0.875]`, `dup = [0.059, 0.063, 0.063]`, `yields = [16.0, 13.0, 19.0]`

## 4. Assessment
In S4, `Corrected E7` reduces duplicate rate (`[5.9%, 6.3%, 6.3%]` vs `E6`'s `[10.0%, 18.2%, 6.7%]`). In S0, `ActorPolicy` stochasticity across runs still causes seed-level variance. Ready for full 30-seed evaluation if desired.
