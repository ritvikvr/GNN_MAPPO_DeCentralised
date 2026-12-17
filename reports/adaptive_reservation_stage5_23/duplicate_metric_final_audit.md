# Stage 5.23 — Duplicate-Event Metric Final Audit

## 1. Exact Mathematical Definition (`src/uav_allocation/environment/simulator.py`)
\[
R_{\mathrm{dup}} = \frac{N_{\mathrm{duplicate\ events}}}{\max(N_{\mathrm{commitments}}, 1)}
\]
where `m["duplicates"]` (`line 724`) aggregates `_abort_duplicate()` calls in `_physics()` (`line 393`) and `_arrive()` (`lines 464, 471`), and `m["commitments"]` counts task commitments.

## 2. Distinction from Simultaneous Duplicate Execution
`m["duplicate_executions"]` (`line 463`) is tracked separately and counts only arrivals at a task already in `EXECUTING` state by another UAV (`0.0` across evaluated Stage 5.17 S0/S4 episodes).
