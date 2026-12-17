# Communication-Aware Decentralized Multi-UAV Task Allocation Using Heterogeneous GATv2-MAPPO and Fault-Tolerant Lease Reservations

## 1. Title & Authors
**Title:** Communication-Aware Decentralized Multi-UAV Task Allocation Using Heterogeneous GATv2-MAPPO and Fault-Tolerant Lease Reservations  
**Repository:** `ritvikvr/GNN_MAPPO_DeCentralised`  
**Status:** Stage 5.22 Consolidated Research Manuscript Draft

## 2. Abstract
Decentralized multi-UAV task allocation under unreliable wireless communication requires balancing task completion, reservation consistency, energy feasibility, and physical collision safety. We present a communication-aware decentralized coordination framework combining a heterogeneous Graph Attention Network v2 (GATv2) actor-critic trained via Multi-Agent Proximal Policy Optimization (MAPPO) under Centralized Training with Decentralized Execution (CTDE), a deterministic lease-based reservation protocol with epoch/version fencing and an 8-step yield cooldown, wind-aware mission energy feasibility checking, and pre-integration Control Barrier Function Quadratic Programming (CBF-QP) velocity filtering. Across 30 matched RNG-controlled held-out seeds (2000000–2000029), the frozen baseline `E0_baseline` achieves 97.50% weighted task completion under nominal communication (S0) and 92.47% under combined communication stress and UAV failures (S4), while maintaining a 3.91% duplicate-abort rate and zero simultaneous duplicate task executions. We also evaluate three adaptive reservation extensions—confidence-weighted arbitration (E4), reliability-adaptive lease/threshold scaling (E7), and actual-mobility-aware arbitration (E9)—and demonstrate that none yields a statistically significant completion improvement over `E0_baseline` while increasing duplicate-abort rates. Finally, we validate scalability from 6 UAVs / 16 tasks to 16 UAVs / 48 tasks under S4 stress and confirm that pre-integration CBF-QP filtering preserves task completion (94.35% vs. 94.89%) with zero observed collisions.

## 3. Introduction
Multi-UAV systems operating in dynamic, contested, or bandwidth-constrained environments must allocate tasks without relying on a single-point-of-failure central coordinator. Classical distributed auction algorithms such as CBBA and ACBBA provide strong convergence guarantees under reliable message passing, whereas learning-based Multi-Agent Reinforcement Learning (MARL) methods often struggle with partial observability, packet loss, and conflicting simultaneous task claims.

## 4. Research Gap & Contributions
As established in the Stage 5.21 novelty audit (`NOVELTY PARTIALLY SUPPORTED`), existing literature addresses graph-based MARL allocation, lease-based distributed reservations, or CBF-QP safety filtering in isolation. Our contribution integrates:
1. A heterogeneous UAV/TASK/BASE GATv2-MAPPO policy with reliability-aware attention bias (`comm_beta * log(reliability)`).
2. A deterministic lease-based reservation protocol with epoch/version fencing, heartbeat-timeout failure detection, and an 8-step yield cooldown providing eventual consistency upon reconnection.
3. Wind-aware mission energy feasibility and pre-integration CBF-QP velocity filtering.
4. A rigorous negative-result and ablation audit showing that `E0_baseline` outperforms adaptive extensions (E4, E7, E9) on duplicate-abort control under combined stress.

## 5. System Model & Problem Formulation
We consider $N$ heterogeneous UAVs, $M$ spatially distributed tasks with deadlines and weights, and $B$ charging bases in a $500\text{m} \times 500\text{m}$ arena. Each UAV has finite battery capacity, kinematic velocity limits, and local communication range subject to packet loss, delay, network partitions, and stochastic UAV failures.

## 6. Heterogeneous Graph & GATv2-MAPPO Architecture
The environment state is encoded as a heterogeneous graph with `UAV`, `TASK`, and `BASE` nodes and `UU`, `UT`, and `UB` directed edges. The decentralized actor uses GATv2 message passing with reliability-biased attention, outputting task selection, reservation protocol intent, confirmation window, and communication gating actions. A centralized critic is used exclusively during CTDE training.

## 7. Fault-Tolerant Lease-Based Reservation Protocol
Reservations transition through `UNASSIGNED -> PROVISIONAL -> CONFIRMED -> EXECUTING -> COMPLETED/RELEASED`. Conflict resolution uses deterministic canonical ordering with epoch/version fencing, `EXECUTING` owner protection, heartbeat-timeout failure detection, and an 8-step yield cooldown. During network partitions, replicas may temporarily hold conflicting local beliefs; upon reconnection, deterministic `merge_claims()` reconciliation restores eventual consistency.

## 8. Wind-Aware Mission Energy Feasibility
Before claiming or executing a task, `FeasibilityChecker` evaluates travel energy under wind-field conditions, task execution energy, and return-to-base reserve margin.

## 9. Pre-Integration CBF-QP Safety Filtering
`CBFSafetyFilter.filter_velocity()` projects nominal UAV velocities onto the safe set defined by pairwise inter-UAV separation barriers prior to physics integration.

## 10. Experimental Setup & Reproducibility
- **Primary Benchmark:** 6 UAVs, 16 tasks, 1 charging base, $500\text{m} \times 500\text{m}$ arena, 30 matched held-out seeds (`2000000–2000029`) with strict Python, NumPy, and PyTorch RNG control.
- **Scenarios:** S0 (nominal communication) and S4 (combined stress: 35% packet loss, 1–4 step delay, intermittent partitions, 0.002/step UAV failure rate).
- **Test Suite:** 74 automated unit, integration, protocol, and safety tests.

## 11. Main Results: S0 Nominal vs. S4 Combined Stress (30 Seeds)
Under S0, `E0_baseline` achieves 97.50% completion, 3.96% duplicate-abort rate, 7.30 J/task, and 30,007 B/UAV/min. Under S4, `E0_baseline` achieves 92.47% completion, 3.91% duplicate-abort rate, 7.63 J/task, and 22,141 B/UAV/min. See `tables/table1_main_comparison.md` and `figures/fig1_main_s0_s4_comparison.png`.

## 12. Adaptive Reservation Extensions (E4, E7, E9) & Negative Results
- **E4 (Confidence-Weighted):** S0 completion 98.44% (+0.95 pp vs. E0, $p=0.0753$), S4 completion 92.01% (-0.46 pp vs. E0, $p=0.6292$), with S4 duplicate-abort rate rising to 13.76%.
- **E7 (Reliability-Adaptive):** S0 completion 98.34% (12.76% dup), S4 completion 91.78% (15.85% dup).
- **E9 (Actual-Mobility-Aware):** S0 completion 98.44% (14.21% dup), S4 completion 92.09% (14.86% dup). E9 is frozen as a negative result.

## 13. Communication Robustness (Packet-Loss Sweep)
Across packet-loss probabilities `{0.0, 0.2, 0.4}` (10 seeds), `E0_baseline` maintains 98.02%, 97.73%, and 98.27% completion, while duplicate-abort rates rise from 1.81% to 4.61% and 6.70%. See `tables/table3_comm_loss_sweep.md` and `figures/fig2_comm_loss_sweep.png`.

## 14. Scalability Analysis (S4, 10 Seeds)
Under S4 combined stress, `E0_baseline` scales from `6u_16t` (94.35% completion, 0.86s/ep) to `8u_24t` (79.65%, 1.07s/ep), `12u_32t` (77.48%, 1.85s/ep), and `16u_48t` (75.02%, 2.84s/ep). See `tables/table4_scalability.md` and `figures/fig3_scalability_s4.png`.

## 15. CBF-QP Safety Validation (S4, 10 Seeds)
Enabling `CBFSafetyFilter` under S4 yields 94.35% completion (vs. 94.89% disabled), 4.56% duplicate-abort rate (vs. 4.31%), and 7.38 J/task (vs. 6.90 J/task), with zero observed collisions. See `tables/table2_cbf_safety.md` and `figures/fig4_cbf_safety_comparison.png`.

## 16. Discussion: Eventual Consistency & Duplicate Metric Semantics
The simulator distinguishes `duplicate_executions` (actual simultaneous task execution, which remained `0.0`) from `duplicate_rate` (mid-flight/arrival aborts and in-flight yields). The protocol guarantees eventual consistency upon reconnection rather than instantaneous global mutual exclusion during partitions.

## 17. Limitations
1. Eventual consistency permits temporary conflicting local beliefs during network partitions.
2. Adaptive extensions (E4, E7, E9) did not outperform `E0_baseline` under combined stress.
3. CBF-QP safety guarantees hold under the modeled kinematic and actuator assumptions.

## 18. Conclusion
`E0_baseline` provides the strongest, most reliable operating point for decentralized multi-UAV task allocation under both nominal and combined-stress conditions, combining high task completion, low duplicate-abort rates, wind-aware energy feasibility, and collision-free CBF-QP execution.

## 19. References
See `reports/adaptive_reservation_stage5_21/references.bib`.
