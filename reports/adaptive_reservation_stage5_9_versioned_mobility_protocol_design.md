# Stage 5.9 — Versioned Mobility-Aware Reservation Arbitration Protocol Design

## 1. Proposed Message Schema & Immutability
Extend `Reservation` (`@dataclass(frozen=True)`) with:
- **Immutable per claim**: `res_uid`, `uav_id`, `task_id`, `version`, `bid`.
- **Immutable per `(version, sequence_number)`**: `sequence_number`, `remaining_eta`, `estimated_energy_cost`, `status`, `timestamp`, `expiry`.
- Any mobility update (e.g., refreshed `remaining_eta`) **must** increment `sequence_number` (or `version` on release) and issue a new `msg_id`; receivers never mutate an existing claim in place.

## 2. Deterministic Order-Independent Arbitration Key
For two valid, non-expired claims $a, b$ on the same `task_id`:
$$K_{\text{mob}}(r) = \big(\text{version},\; \text{status},\; -\text{round}(J(r), 6),\; \text{round}(\text{bid}, 6),\; -\text{uav\_id},\; \text{res\_uid}\big)$$
- Higher `version` > higher `status` (`EXECUTING` > `CONFIRMED` > `PROVISIONAL`) > **lower** mobility cost $J(r)$ > higher `bid` > lower `uav_id` > `res_uid`.
- Because $K_{\text{mob}}(r)$ is a total order over immutable fields, every replica receiving the same set of valid claims selects the identical winner regardless of arrival order.

## 3. Normalized Mobility Cost $J(i,t)$ (Lower is Better)
$$J(i,t) = w_a \cdot \min\left(1, \frac{\text{remaining\_eta}}{\max(1, \text{deadline} - t)}\right) + w_e \cdot \min\left(1, \frac{\text{estimated\_energy\_cost}}{\text{capacity}}\right)$$
(Avoids double-counting distance and ETA by using `remaining_eta` + `estimated_energy_cost`.)

## 4. Staleness & Clock Handling
- Timestamps are **local discrete simulation steps** (no synchronized wall-clock assumption).
- A claim with `version < epoch(tid)` or `sequence_number < stored.sequence_number` (same `res_uid`) is rejected as `Outcome.STALE`.
- `RELEASED` and `COMPLETED` (`done`) tombstones are preserved so stale live claims cannot resurrect completed/released tasks.

## 5. Eventual Convergence & Safety/Liveness Trade-Offs
- **Assumptions**: Connectedness resumes after partitions, anti-entropy/reappearance exchange delivers live claims, and `winner()` uses $K_{\text{mob}}(r)$.
- **Guarantee**: **Eventual reservation consistency** upon reconnection (not instantaneous global mutual exclusion during partitions).

## 6. Failure Scenario Walkthroughs
1. **Simultaneous claims**: Both `PROVISIONAL` → $K_{\text{mob}}$ selects lower $J$ (or lower `uav_id` on tie).
2. **Shorter remaining ETA**: Same `version` & `status` → UAV with lower `remaining_eta` wins.
3. **Delayed old claim**: `version < cur_epoch` or `sequence_number < stored` → `Outcome.STALE`.
4. **Partition split**: Both `CONFIRMED` locally → on reconnection, `merge_claims()` + $K_{\text{mob}}$ reconciles deterministically.
5. **Executing owner**: `EXECUTING` > `CONFIRMED` in $K_{\text{mob}}$ → executing owner is never displaced.
6. **Invalid/expired mobility snapshot**: `t > expiry` → `detect_stale_reservations(t)` purges the claim.

## 7. Proposed Experiment & Recommendation
- **Setup**: 6 UAVs, 16 Tasks, 1 Base, 500m × 500m, 30 seeds (`2000000`–`2000029`), S0 & S4, RNG-controlled, comparing `E0`, `E7`, and `E9_mobility_aware`.
- **Recommendation**: **Ready for prototype implementation** if desired, as $K_{\text{mob}}(r)$ preserves order-independence and `EXECUTING` protection.

*Design complete. No code was modified and no benchmark was run.*
