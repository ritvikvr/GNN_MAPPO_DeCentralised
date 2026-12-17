# Stage 5.22.1 — Duplicate Metric Semantics Audit

## 1. Source Code Verification (`src/uav_allocation/environment/simulator.py`)
- **Aggregate Duplicate-Event Rate (`line 724`):**
  `duplicate_rate = m["duplicates"] / max(m["commitments"], 1)`
- **Events Contributing to `m["duplicates"]`:**
  1. **Physics-level duplicate aborts (`line 393`):** `_abort_duplicate(u, t, comp, task)` called during `_physics()` when an in-flight UAV detects a higher-ranked confirmed claim.
  2. **Arrival-time duplicate aborts (`lines 464, 471`):** `_abort_duplicate(u, t, comp, task)` called during `_arrive()` if another UAV already completed or is executing the task.
- **Simultaneous Duplicate Executions (`line 463`):**
  `m["duplicate_executions"]` is incremented separately only when a UAV arrives at a task that is already being executed (`EXECUTING`) by another UAV.

## 2. Manuscript Terminology Correction
- The manuscript must **not** refer to `duplicate_rate` as a "collision rate" or "simultaneous duplicate execution rate."
- **Approved Wording:** *"Aggregate duplicate-event rate, comprising specified in-flight yield and duplicate-abort events."*
