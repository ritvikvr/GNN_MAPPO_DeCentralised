# Stage 5.16 — Actual Mobility Arbitration Validation & Pre-Benchmark Audit

**Recommendation**: **`READY`** for the corrected 30-seed benchmark.

## 1. Actual Input Data-Flow Audit
All 3 `self.coord.request()` call sites in `src/uav_allocation/environment/simulator.py` (lines 282, 526, 639) pass `remaining_eta=float(feas.eta[0])`, `estimated_energy_cost=float(feas.e_travel[0])`, and `capacity=float(u.capacity)` directly from `FeasibilityChecker.check()` for that exact `(uav, task)` pair. No placeholder constants remain.

## 2. Controlled & Integrity Test Results
- **Full Suite**: `PYTHONPATH=src /opt/homebrew/Caskroom/miniconda/base/envs/gcbf/bin/python -m pytest tests/` → **74 passed, 0 failed** in 15.07s.
- **Controlled E9 Tests** (`tests/test_e9_mobility_reservation.py`, 7/7 passed):
  - ETA-dominated & E7-vs-E9 winner change (`test_e9_changes_winner_vs_e7_and_rejects_negative_inputs`, `test_actual_mobility_inputs_from_feasibility_checker`).
  - Deterministic tie-breaking (`test_lower_mobility_cost_wins_and_equal_cost_tiebreaks`).
  - Receiver-time invariance & stale `EXECUTING` after `RELEASED`/`COMPLETED` (`test_stale_executing_after_released_and_receiver_time_invariance`, `test_executing_protection_and_tombstones`).
  - `NaN`, `inf`, negative, and zero-capacity rejection.

## 3. Remaining Limitations
- `E9` provides **eventual reservation consistency** upon reconnection, not instantaneous global mutual exclusion during network partitions.
