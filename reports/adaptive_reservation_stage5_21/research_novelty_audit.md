# Stage 5.21 — Literature Review, Research Novelty Audit & Comparative Positioning

## 1. Executive Summary
- **Decision**: **`NOVELTY PARTIALLY SUPPORTED`**
- **Rationale**: Individual building blocks—`GATv2` (Brody et al., 2022), `MAPPO` (Yu et al., 2022), `CBBA/ACBBA` (Choi et al., 2009; Johnson et al., 2011), and `CBF-QP` (Ames et al., 2017)—are established in prior literature. The defensible contribution of this repository lies in **system-level integration** and **reproducible empirical evaluation** of reliability-biased heterogeneous `GATv2-MAPPO` with fault-tolerant lease-based reservations (epoch fencing, heartbeat-timeout detection, 8-step yield cooldown, eventual post-partition reconciliation), wind-aware mission energy feasibility, and pre-integration `CBF-QP` safety.

## 2. Current Implementation Audit
- **Heterogeneous Graph & GATv2**: `UAV`, `TASK`, `BASE` nodes; `UU`, `UT`, `UB` edges; `DenseGATv2` with `comm_beta * log(reliability)` (*Implemented & verified*).
- **CTDE MAPPO**: `CentralizedCritic` + decentralized `GraphActor` with 4 policy heads (*Implemented & experimentally validated*).
- **Reservation Protocol (`E0_baseline`)**: Deterministic `winner()`, renewable leases, epoch fencing, heartbeat-timeout detection, 8-step `yield_cooldown`, eventual post-partition reconciliation (*Implemented & experimentally validated*).
- **Wind-Aware Energy & CBF-QP**: Integrated into `FeasibilityChecker` and `UAVTaskEnv._physics()` (*Implemented & experimentally validated*).
- **Frozen/Diagnostic Variants**: `E8` (diagnostic instrumentation only); `E9` (frozen—no statistically significant benefit in Stage 5.17).

## 3. Three Closest Papers
1. **CBBA (Choi et al., 2009, IEEE T-RO)** — Decentralized auction-based multi-UAV task allocation; lacks learned GNN/MAPPO policies and CBF-QP safety.
2. **ACBBA (Johnson et al., 2011, AIAA)** — Asynchronous consensus under delayed communication; lacks learned reliability-biased attention and wind-aware energy feasibility.
3. **MAPPO (Yu et al., 2022, NeurIPS)** — CTDE multi-agent PPO; lacks heterogeneous GATv2, fault-tolerant lease reservations, and CBF-QP safety.

## 4. Recommended Research Title & Contribution Statement
- **Recommended Title**: *Communication-Aware Heterogeneous GATv2-MAPPO with Fault-Tolerant Lease Reservations and CBF-QP Safety for Decentralized Multi-UAV Task Allocation*
- **Recommended Contribution (Conservative System-Level + Experimental)**: We present an integrated, reproducible decentralized multi-UAV allocation framework combining reliability-biased heterogeneous `GATv2-MAPPO` with epoch-fenced renewable task leases, heartbeat-timeout failure detection, 8-step yield cooldowns, wind-aware mission energy feasibility, and pre-integration `CBF-QP` velocity filtering, evaluated across nominal, degraded-communication, partition, and UAV-failure regimes.

## 5. Next Steps for Stage 5.22
- Freeze `E0_baseline` as the primary operating configuration and finalize the paper-ready tables/figures from Stages 5.17–5.20 without modifying source code.
