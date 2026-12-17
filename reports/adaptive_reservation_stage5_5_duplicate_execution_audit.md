# Stage 5.5 — Duplicate Task Execution Root-Cause Analysis

## 1. Duplicate Metric Definition Audit (`simulator.py`)
- `self.m["duplicates"]` (and `duplicate_rate = duplicates / max(1, completed + duplicates)`) aggregates:
  1. **Mid-flight / arrival aborts** (`_abort_duplicate()` in `_physics()` and `_arrive()` when `task.status == IN_PROGRESS` or `terminal`).
  2. **In-flight `yield` events** (`_handle_event()` when `name == "yield"` and `u.status in (EN_ROUTE, EXECUTING)`).
- **Actual simultaneous `EXECUTING`**: Tracked separately by `self.m["duplicate_executions"]` in `_arrive()`, which remained **0.0** (the arrival-time guard prevents two UAVs from simultaneously entering `EXECUTING`).

## 2. S4 Stage 5.4 Comparison (30 Seeds)
| Variant | `duplicate_rate` | `duplicates` / ep | `yields` / ep |
| :--- | :---: | :---: | :---: |
| `E0_baseline` | **3.91%** | **0.67** | $15.5$ |
| `E6_full_proposed` | $13.76\%$ | $2.67$ | $12.9$ |
| `E7_corrected` | $15.85\%$ | $3.10$ | **12.6** |

## 3. Root-Cause Classification
- **Primary Cause (E7 vs. E0)**: `E7_corrected` raises `L_min_eff = 10` and `hyst_eff = 0.255` in S4, reducing early `yields` (`12.6` vs. `15.5`), which extends the lifetime of conflicting local `CONFIRMED` beliefs during packet loss/partitions and converts early yields into late mid-flight/arrival aborts (`3.10` vs. `0.67`).
- **Safety vs. Liveness Trade-Off**: Strict global mutual exclusion during partitions cannot be guaranteed without blocking; eventual consistency + arrival-time fencing prevents simultaneous `EXECUTING` (`duplicate_executions = 0.0`).

## 4. Recommended Minimal Next Experiment
- Trigger **mid-flight early-yield** on `EN_ROUTE` UAVs when a higher-ranked `CONFIRMED` claim is received, rather than waiting for arrival-time `_abort_duplicate()`.

*Stopped after diagnostic report per instructions.*
