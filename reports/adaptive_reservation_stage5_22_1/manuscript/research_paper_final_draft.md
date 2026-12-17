# Communication-Aware Decentralized Multi-UAV Task Allocation Using Heterogeneous GATv2-MAPPO and Fault-Tolerant Lease Reservations

## 1. Title & Authors
**Title:** Communication-Aware Decentralized Multi-UAV Task Allocation Using Heterogeneous GATv2-MAPPO and Fault-Tolerant Lease Reservations  
**Repository:** `ritvikvr/GNN_MAPPO_DeCentralised`  
**Status:** Stage 5.22.1 Audited Final Manuscript Draft

## 2. Abstract
Decentralized multi-UAV task allocation under unreliable wireless communication requires balancing task completion, reservation consistency, energy feasibility, and physical safety. We present a communication-aware decentralized coordination framework combining a heterogeneous Graph Attention Network v2 (GATv2) actor-critic trained via Multi-Agent Proximal Policy Optimization (MAPPO) under Centralized Training with Decentralized Execution (CTDE), a deterministic lease-based reservation protocol with epoch/version fencing and an 8-step yield cooldown, wind-aware mission energy feasibility checking, and an integrated and empirically evaluated Control Barrier Function Quadratic Programming (CBF-QP) safety filter. Across 30 matched RNG-controlled held-out seeds (2000000–2000029), the frozen baseline `E0_baseline` achieves 97.50% weighted task completion under nominal communication (S0) and 92.47% under combined communication stress and UAV failures (S4), while maintaining a 3.96% (S0) and 3.91% (S4) aggregate duplicate-event rate (comprising specified in-flight yield and duplicate-abort events) and zero simultaneous duplicate task executions. We evaluate three adaptive reservation extensions—confidence-weighted arbitration (E4), reliability-adaptive lease/threshold scaling (E7), and actual-mobility-aware arbitration (E9)—and show that none yields a statistically significant completion improvement over `E0_baseline` while increasing aggregate duplicate-event rates. Across increasing fleet/task configurations under S4 stress (10 seeds), computational runtime increased with system size (0.86s to 2.84s per episode) while weighted task completion declined (94.35% at 6 UAVs / 16 tasks to 75.02% at 16 UAVs / 48 tasks). Enabling the CBF-QP safety filter under S4 (10 seeds) preserved task completion (94.35% vs. 94.89% disabled).

## 3. Introduction
Multi-UAV systems operating in dynamic, bandwidth-constrained environments must allocate tasks without relying on a single-point-of-failure central coordinator. Classical distributed auction algorithms such as CBBA and ACBBA provide strong convergence guarantees under reliable message passing, whereas learning-based Multi-Agent Reinforcement Learning (MARL) methods often struggle with partial observability, packet loss, and conflicting simultaneous task claims.

## 4. Research Gap & Contributions
Per the Stage 5.21 and 5.22.1 novelty audit (`NOVELTY PARTIALLY SUPPORTED`), our contribution lies in the integrated, empirically audited system rather than claiming novelty for any single constituent algorithm:
1. A heterogeneous UAV/TASK/BASE GATv2-MAPPO policy with reliability-aware attention bias (`comm_beta * log(reliability)`), executing strictly from locally available observations and modeled communication-mesh messages.
2. A deterministic lease-based reservation protocol with epoch/version fencing, heartbeat-timeout failure detection, and an 8-step yield cooldown providing eventual consistency upon reconnection.
3. Wind-aware mission energy feasibility and an integrated pre-integration CBF-QP velocity filter.
4. A rigorous negative-result and ablation audit showing that `E0_baseline` outperforms adaptive extensions (E4, E7, E9) on aggregate duplicate-event control under combined stress.

## 5. Problem Formulation
We consider $N$ heterogeneous UAVs, $M$ spatially distributed tasks with deadlines and weights, and $B$ charging bases in a $500\text{m} \times 500\text{m}$ arena. Each UAV has finite battery capacity, kinematic velocity limits, and local communication range subject to packet loss, delay, network partitions, and stochastic UAV failures.

## 6. Heterogeneous GATv2 Architecture & CTDE MAPPO
The environment state is encoded as a heterogeneous graph with `UAV`, `TASK`, and `BASE` nodes and `UU`, `UT`, and `UB` directed edges. During decentralized execution, each actor receives only locally available observations and neighbor/task information respecting modeled range, packet loss, delay, and partition constraints. The centralized critic is restricted to CTDE training.

## 7. Fault-Tolerant Lease-Based Reservation Protocol
Reservations transition through `UNASSIGNED -> PROVISIONAL -> CONFIRMED -> EXECUTING -> COMPLETED/RELEASED`. Conflict resolution uses deterministic canonical ordering with epoch/version fencing, `EXECUTING` owner protection, heartbeat-timeout failure detection, and an 8-step yield cooldown. During network partitions, replicas may temporarily hold conflicting local beliefs; upon reconnection, deterministic `merge_claims()` reconciliation restores eventual consistency (not instantaneous global mutual exclusion).

## 8. Wind-Aware Mission Energy Feasibility
Before claiming or executing a task, `FeasibilityChecker` evaluates travel energy under wind-field conditions, task execution energy, and return-to-base reserve margin.

## 9. Integrated CBF-QP Safety Filtering
`CBFSafetyFilter.filter_velocity()` is invoked inside `UAVTaskEnv._physics()` to project nominal UAV velocities onto pairwise separation constraints prior to kinematic integration.

## 10. Experimental Setup & Reproducibility
- **Primary Benchmark:** 6 UAVs, 16 tasks, 1 charging base, $500\text{m} \times 500\text{m}$ arena, 30 matched held-out seeds (`2000000–2000029`) with strict Python, NumPy, and PyTorch RNG control.
- **Scenarios:** S0 (nominal communication) and S4 (combined stress: 35% packet loss, 1–4 step delay, intermittent partitions, 0.002/step UAV failure rate).
- **Test Suite:** 74 automated tests (`pytest tests/`).

## 11. Main Results: S0 Nominal vs. S4 Combined Stress (30 Seeds)
Under S0, `E0_baseline` achieves 97.50% weighted completion, 3.96% aggregate duplicate-event rate, 7.30 J/task, and 30,007 B/UAV/min. Under S4, `E0_baseline` achieves 92.47% weighted completion, 3.91% aggregate duplicate-event rate, 7.63 J/task, and 22,141 B/UAV/min, with zero simultaneous duplicate task executions.

## 12. Adaptive Reservation Extensions (E4, E7, E9)
- **E4 (Confidence-Weighted):** S0 completion 98.44% (+0.95 pp vs. E0, $p=0.0753$), S4 completion 92.01% (-0.46 pp vs. E0, $p=0.6292$), with S4 aggregate duplicate-event rate rising to 13.76%.
- **E7 (Reliability-Adaptive):** S0 completion 98.34% (12.76% duplicate-event rate), S4 completion 91.78% (15.85% duplicate-event rate).
- **E9 (Actual-Mobility-Aware):** S0 completion 98.44% (14.21% duplicate-event rate), S4 completion 92.09% (14.86% duplicate-event rate). E9 is frozen as a negative result.

## 13. Communication Robustness (Packet-Loss Sweep, 10 Seeds)
Across `loss_prob` $\in \{0.0, 0.2, 0.4\}$, `E0_baseline` maintains 98.02%, 97.73%, and 98.27% weighted completion, while aggregate duplicate-event rates rise from 1.81% to 4.61% and 6.70%.

## 14. Scalability Analysis (S4, 10 Seeds)
The framework was evaluated across increasing fleet/task configurations under S4 combined stress. Computational runtime increased with system size (`0.86s` at `6u_16t`, `1.07s` at `8u_24t`, `1.85s` at `12u_32t`, `2.84s` at `16u_48t`), while weighted task completion declined (`94.35%` at `6u_16t`, `79.65%` at `8u_24t`, `77.48%` at `12u_32t`, `75.02%` at `16u_48t`), indicating that larger-scale coordination remains an important optimization challenge.

## 15. Safety Evaluation: CBF-QP Filtering (S4, 10 Seeds)
We evaluate the integrated CBF-QP safety filter under S4. With `cbf_enabled=True`, `E0_baseline` achieves 94.35% weighted completion, 4.56% aggregate duplicate-event rate, and 7.38 J/task, compared to 94.89% completion, 4.31% duplicate-event rate, and 6.90 J/task with `cbf_enabled=False`. Because `cbf_comparison.csv` does not log collision counts or minimum inter-UAV separation, we report operational impact rather than claiming formal collision-free guarantees.

## 16. Discussion & Limitations
1. The simulator's `duplicate_rate` is an aggregate duplicate-event rate (comprising specified in-flight yield and duplicate-abort events), distinct from `duplicate_executions` (simultaneous task execution, which remained `0.0`).
2. The reservation protocol provides eventual consistency upon reconnection, not instantaneous global mutual exclusion during partitions.
3. Adaptive extensions (E4, E7, E9) did not outperform `E0_baseline` under combined stress.
4. Larger-scale coordination (`16u_48t`) exhibits completion degradation under S4 stress.

## 17. Conclusion
`E0_baseline` provides the strongest, most reliable operating point for decentralized multi-UAV task allocation under both nominal and combined-stress conditions, combining high task completion, low aggregate duplicate-event rates, wind-aware energy feasibility, and an integrated CBF-QP safety filter.

## 18. References
See `reports/adaptive_reservation_stage5_21/references.bib`.
