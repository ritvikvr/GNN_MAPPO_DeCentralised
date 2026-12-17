# Consolidated Research & Engineering Report

**Repository**: `ritvikvr/GNN_MAPPO_DeCentralised`  
**Scope**: Decentralized Multi-UAV Task Allocation with Communication-Aware GATv2-MAPPO, Fault-Tolerant Lease Reservations, Wind-Aware Mission Energy Feasibility, and CBF-QP Collision Avoidance.

---

## 1. Core Architectural & Algorithmic Improvements

1. **Fault-Tolerant Distributed Reservation Protocol** ([`src/uav_allocation/coordination/reservations.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/coordination/reservations.py), [`src/uav_allocation/coordination/protocol.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/coordination/protocol.py)):
   - **Heartbeat-Timeout Failure Detection**: Replaced the centralized `alive` oracle in `CoordinationLayer.begin_step()` with local `neighbor_timeout` silence detection (`_last_heard`).
   - **Stale-Update & Renewal Protection**: `LocalReservationTable.receive_claim()` rejects outdated versions and older `(status, timestamp, expiry)` renewals as `Outcome.STALE`; `tick()` runs `detect_stale_reservations(t)`.
   - **Post-Split Claim Merging**: When a network partition heals (`_was_partitioned` → `False`), UAVs immediately broadcast `live_claims()` to reconcile conflicting local confirmations.
   - **8-Step Yield Cooldown**: Preserved per-UAV, per-task `yield_cooldown` quarantine (`t + 8`) to eliminate preemption thrashing.
   - **Distributed-Systems Guarantee**: Provides **eventual reservation consistency** upon reconnection, prioritizing availability during partitions rather than blocking for global mutual exclusion.

2. **Communication-Aware Heterogeneous GATv2** ([`src/uav_allocation/models/graph_actor.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/models/graph_actor.py)):
   - `DenseGATv2.forward()` incorporates reliability-biased attention (`comm_beta * log(reliability)`) with zero-NaN neighbour masking (`last_alpha` logged for diagnostics).
   - `HeteroLayer.forward()` actively passes `rel_uu = torch.sigmoid(eu_uu[..., 0]).clamp(min=1e-4, max=1.0)` on every forward pass.

3. **Wind-Aware Mission Energy & CBF-QP Safety** ([`src/uav_allocation/safety/feasibility.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/safety/feasibility.py), [`src/uav_allocation/safety/cbf.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/safety/cbf.py), [`src/uav_allocation/environment/simulator.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/environment/simulator.py)):
   - **Wind-Aware Energy**: `FeasibilityChecker.check(..., wind=self.wind.vec)` accounts for directional headwind/tailwind on both outbound and return-to-base legs.
   - **CBF-QP Collision Filter**: `CBFSafetyFilter.filter_velocity()` enforces pairwise and dynamic-obstacle safety constraints during `EN_ROUTE` flight with an explicit repulsive emergency fallback, plus executor-side fencing in `_arrive()`.

4. **Decentralised Baselines Added** ([`src/uav_allocation/baselines/cbba.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/baselines/cbba.py)):
   - Added `ACBBA` (asynchronous CBBA) and `QianFuOneShotLease` (one-shot fixed-duration lease without renewal).

---

## 2. Prioritized Ablation Results (10 Seeds, S4 Combined Stress)
*Source*: [`results/prioritized_ablations/summary.csv`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/results/prioritized_ablations/summary.csv)

| Ablation Arm | Weighted Completion (%) | 95% Bootstrap CI | Duplicate Rate (%) |
| :--- | :---: | :---: | :---: |
| **0. Full Proposed** | **68.26%** | `[64.59, 71.48]` | **8.54%** |
| **1. Standard GATv2 (no reliability bias)** | $65.41\%$ | `[62.36, 68.88]` | $10.96\%$ |
| **4. No Stale-Update Protection** | $62.38\%$ | `[57.25, 67.05]` | $21.71\%$ |
| **5. No 8-Step Yield Cooldown** | $47.15\%$ | `[42.87, 51.15]` | $22.46\%$ |
| **6. No Wind-Aware Energy Check** | $64.04\%$ | `[59.05, 68.85]` | $10.49\%$ |
| **7. CBF Disabled** | $67.50\%$ | `[64.75, 70.87]` | $18.88\%$ |

---

## 3. Standalone Protocol Contribution (10 Seeds, S4 Combined Stress)
*Source*: [`results/protocol_contribution/summary.csv`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/results/protocol_contribution/summary.csv)

- **Version/Epoch Fencing**: Disabling version/epoch handling drops completion from **66.60% → 54.19%** (**−12.41 pp**) and spikes duplicates from **19.34% → 31.27%**.
- **Communication Gating**: Disabling send-gating drops completion from **66.60% → 54.45%** and increases bandwidth per completed task from **170.8k → 220.2k B/task**.
- **Reconciliation Latency**: Post-split claim merging achieves **0.0-step reconciliation latency** upon partition healing.

---

## 4. 20-Seed Distributed-Systems Study (S4 Combined Stress)
*Source*: [`results/distributed_systems_study/`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/results/distributed_systems_study/)

1. **Decentralised Baselines**:
   - `gatv2_mappo`: **67.12%** `[65.13, 69.27]` vs. `claim_timeout_only`: **64.21%** `[61.79, 66.61]` (**+2.91 pp**).
   - `cbba` / `acbba`: **69.87%** `[67.84, 72.07]`; `qian_fu_oneshot`: **74.80%** `[72.43, 76.97]`.
2. **Lease × Renew Sweep**:
   - `lease_duration = 6` collapses to **0.00%**; **`lease_duration = 24, renew_period = 4`** is optimal (**70.51%** nominal, **50.47%** under high loss/outage/partition).
3. **Clock Skew & Fencing**:
   - `skew_std = 2.0` drops completion from **54.50% → 34.00%** and spikes duplicates from **28.40% → 47.46%**, while `duplicate_executions` remains **0.0**.

---

## 5. Verification
- **Automated Test Suite**: `PYTHONPATH=src pytest tests/` → **59/59 passed** (including `test_merge_algebra.py` for associativity, commutativity, and idempotency).

---

## 6. Final Research Closure (30 Matched Test Seeds, S4 Combined Stress)
*Source*: [`results/final_closure/summary.csv`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/results/final_closure/summary.csv)

| Arm | Weighted Completion (%) | 95% Bootstrap CI | Duplicate Rate (%) | Yields | Bytes / UAV / min |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **CBBA / ACBBA** | **67.15%** | `[65.34, 69.06]` | $0.00\%$ | $0.0$ | $35.7$ |
| **GATv2-MAPPO + Qian-Fu One-Shot** | **62.55%** | `[60.71, 64.50]` | $18.08\%$ | $47.0$ | $23,242$ |
| **GATv2-MAPPO + Claim-Timeout-Only** | $60.20\%$ | `[58.39, 62.00]` | $18.25\%$ | $51.0$ | $20,354$ |
| **GATv2-MAPPO + Renewable Lease** | $52.73\%$ | `[50.64, 54.73]` | $33.51\%$ | $210.6$ | $38,846$ |

- **Root Cause of S4 Gap**: Periodic renewals (`renew_period=4`) + protocol-head `DEFEND/YIELD` interactions under 35% loss and 1–4 step delay trigger **4.5× more yields** (`210.6` vs. `47.0`) than Qian-Fu one-shot leases.
- **Guarantee**: Eventual reservation consistency upon reconnection (not instantaneous global mutual exclusion during partitions).
