# Stage 5.8 — Mobility-Aware Reservation Conflict Resolution: Feasibility & Design

## 1. Existing Implementation Audit & Available Local Information
- Currently, `LocalReservationTable.receive_claim()` arbitrates conflicts via `winner(ex, res)` using `(version, status, round(bid, 6), -uav_id)`.
- **Locally Available at Decision Time**:
  - Ego UAV position `u.pos`, speed `u.speed`, energy `u.energy`, and `tab.tasks[tid]` (task position, deadline, service duration) → remaining distance $D(i,t)$ and ETA $A(i,t)$ are locally computable.
  - Peer `NeighborInfo` (from last received `HEARTBEAT`, which may be stale under packet loss/partitions).
  - **Not** reliably available without extra communication: rival UAV's exact instantaneous remaining distance under packet loss.

## 2. Candidate Mathematical Formulation
$$J(i,t) = w_d \tilde{D}(i,t) + w_a \tilde{A}(i,t) + w_e \tilde{E}(i,t) + w_u \tilde{U}(i,t) + w_c C(i,t)$$
where $\tilde{D} = d / (\text{arena}\sqrt{2})$, $\tilde{A} = \text{ETA} / (\text{deadline} - t)$, $\tilde{E} = E_{\text{need}} / \text{capacity}$, $\tilde{U} = \text{priority} / \max\text{priority}$, and $C(i,t)$ is calibrated policy confidence (not raw GATv2 attention).

## 3. Comparison of Alternatives
- **A. Deterministic Ranking (Current E7)**: Guaranteed convergence on shared claims; ignores remaining travel distance once `CONFIRMED`.
- **B. Mobility-Aware Yielding**: Reduces wasted transit distance, but risks asymmetric local views (if rival `NeighborInfo` is stale) and potential starvation if far UAVs repeatedly yield.
- **C. Confidence + Mobility-Aware Yielding**: Dampens noisy reversals under packet loss, but adds tuning complexity.
- **D. Bounded Challenge + Mobility**: Requires embedding `remaining_eta` in `Reservation` messages to keep both replicas symmetric.

## 4. Literature & Novelty Assessment
- Mobility-aware auctions (CBBA, distributed task reallocation) are well-established; generic mobility-aware reservations are **not** novel.
- A defensible contribution requires showing that embedding `remaining_eta` into `Reservation` + reliability-gated yielding reduces wasted transit energy without breaking eventual convergence.

## 5. Proposed Experiment & Recommendation
- **Setup**: 6 UAVs, 16 Tasks, 1 Base, 500m × 500m, 30 seeds (`2000000`–`2000029`), S0 & S4, RNG-controlled, comparing `E0`, `E7`, and mobility-aware variant.
- **Recommendation**: **Revise before implementing** — only proceed if `remaining_eta` is stamped into `Reservation` at broadcast time so both sides compare symmetric, order-independent values (preserving eventual convergence).

*Design complete. No algorithm code was modified.*
