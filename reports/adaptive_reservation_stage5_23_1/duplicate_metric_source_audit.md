# Stage 5.23.1 — Duplicate-Event Metric Source Audit

## 1. Exact Event Taxonomy (`src/uav_allocation/environment/simulator.py`)
| Event | Source Location | Increments `m["duplicates"]`? | Increments Another Counter? |
|---|---|---|---|
| Physics duplicate abort | `line 393` -> `_abort_duplicate()` (`line 480`) | Yes | No |
| Arrival duplicate abort | `lines 464, 471` -> `_abort_duplicate()` (`line 480`) | Yes | `m["duplicate_executions"]` (`line 463`) if task is `EXECUTING` |
| Proactive yield (E8 diagnostic) | `lines 606–608` | Yes | `m["proactive_yields"]` (`line 606`) |
| Simultaneous duplicate execution | `line 463` | Via `_abort_duplicate()` (`line 464`) | `m["duplicate_executions"]` (`line 463`) |

## 2. Denominator & Mathematical Definition
- **Denominator:** `m["commitments"]` (`line 301`), counting task commitments per episode (reset each episode). Because multiple duplicate events can occur per commitment, $R_{\mathrm{dup}}$ is an operational aggregate ratio rather than a bounded probability.
- **Approved Formula:**
\[
R_{\mathrm{dup}} = \frac{N_{\mathrm{duplicate\ events}}}{\max(N_{\mathrm{commitments}}, 1)}
\]
distinct from $N_{\mathrm{duplicate\ executions}}$ (`0.0` across evaluated Stage 5.17 S0/S4 episodes).
