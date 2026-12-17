# Architecture & Dependency Map

## 1. Execution Separation
| Layer | Mode | Components |
| :--- | :--- | :--- |
| **Centralized Training (CTDE)** | Training-only | `CentralizedCritic`, `MAPPOTrainer` |
| **Decentralized Policy Inference** | Runtime | `GraphBuilder` (local obs only) → `GraphActor` (GATv2) → 4 heads (Task, Protocol, Window, CommGate) |
| **Decentralized Message Exchange** | Runtime | `CoordinationLayer` ↔ `CommNetwork` (lossy, delayed, partitioned) ↔ `LocalReservationTable` |
| **Simulator-Level Orchestration** | Environment | `UAVTaskEnv.step()` (physics, wind, CBF-QP, task arrival/completion) |

## 2. Data Flow
`UAVTaskEnv._obs()` → `GraphBuilder.build()` (local `LocalReservationTable` only) → `GraphActor.forward()` (reliability-biased `DenseGATv2`) → `decode_action()` → `CoordinationLayer.request()` → `CommNetwork.broadcast()` → `LocalReservationTable.receive_claim()` → `FeasibilityChecker.check()` → `CBFSafetyFilter.filter_velocity()` → `p(t+dt) = p(t) + u_safe * dt`.
