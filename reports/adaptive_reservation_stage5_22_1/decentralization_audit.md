# Stage 5.22.1 — Decentralized Execution Audit

## 1. Actor Execution vs. Centralized Critic
- **Decentralized Actor:** During execution, each UAV constructs its local heterogeneous graph observation from its own state (position, velocity, battery, current task) and neighbor/task information received via the modeled communication mesh (subject to range limits, packet loss, delay, and partitions).
- **Centralized Critic:** Used exclusively during CTDE training in MAPPO and is not invoked during decentralized execution.
- **No Future/Global State Leakage:** The actor does not access future task arrivals or global ground-truth state bypassing the communication model.
