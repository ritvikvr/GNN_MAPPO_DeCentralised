# Communication-Aware Decentralized Multi-UAV Task Allocation Using Heterogeneous GATv2-MAPPO and Fault-Tolerant Lease Reservations

## 1. Title & Authors
**Title:** Communication-Aware Decentralized Multi-UAV Task Allocation Using Heterogeneous GATv2-MAPPO and Fault-Tolerant Lease Reservations  
**Repository:** `ritvikvr/GNN_MAPPO_DeCentralised`  
**Status:** Stage 5.23 Statistically Validated & Audited Manuscript

## 2. Abstract
Decentralized multi-UAV task allocation under unreliable wireless communication requires balancing task completion, reservation consistency, energy feasibility, and physical safety. We present a communication-aware decentralized coordination framework combining a heterogeneous Graph Attention Network v2 (GATv2) actor-critic trained via Multi-Agent Proximal Policy Optimization (MAPPO) under Centralized Training with Decentralized Execution (CTDE), a deterministic lease-based reservation protocol with epoch/version fencing and an 8-step yield cooldown, wind-aware mission energy feasibility checking, and an integrated and empirically evaluated Control Barrier Function Quadratic Programming (CBF-QP) safety filter. Across 30 matched RNG-controlled held-out seeds (2000000–2000029), the frozen baseline `E0_baseline` achieves 97.50% weighted task completion under nominal communication (S0) and 92.47% under combined communication stress and UAV failures (S4), while maintaining a 3.96% (S0) and 3.91% (S4) aggregate duplicate-event rate (comprising specified in-flight yield and duplicate-abort events) and zero simultaneous duplicate task executions. Comparative evaluations of three adaptive reservation extensions—confidence-weighted arbitration (E4), reliability-adaptive lease/threshold scaling (E7), and actual-mobility-aware arbitration (E9)—show no statistically significant completion differences relative to `E0_baseline` (Holm-adjusted $p \ge 0.6777$), while all three exhibit statistically significantly higher aggregate duplicate-event rates (Holm-adjusted $p \le 0.000559$). In preliminary 10-seed scalability evaluations under S4 stress, computational runtime increased with system size (0.86s to 2.84s per episode) while weighted task completion declined (94.35% at 6 UAVs / 16 tasks to 75.02% at 16 UAVs / 48 tasks). Enabling the CBF-QP safety filter under S4 (10 seeds) yielded 94.35% completion versus 94.89% disabled (Holm-adjusted $p=1.0$).

## 3. Introduction & Research Gap
Per the Stage 5.21–5.23 novelty audit (`NOVELTY PARTIALLY SUPPORTED`), individual components (GATv2, MAPPO, lease-based reservations, wind-aware energy models, CBF-QP) are established in prior literature. Our contribution is their integrated, decentralized combination under unreliable communication, together with a rigorous statistical and negative-result audit.

## 4. System Architecture & Protocol
- **Decentralized Execution:** Each actor receives only locally available observations and neighbor/task information respecting modeled range, packet loss, delay, and partition constraints; the centralized critic is restricted to CTDE training.
- **Reservation Protocol:** Deterministic canonical ordering with epoch/version fencing, `EXECUTING` owner protection, heartbeat-timeout failure detection, and an 8-step yield cooldown, providing eventual consistency upon reconnection.
- **Duplicate-Event Metric:** $R_{\mathrm{dup}} = N_{\mathrm{duplicate\ events}} / \max(N_{\mathrm{commitments}}, 1)$, distinct from simultaneous duplicate execution ($N_{\mathrm{duplicate\ executions}}$).
- **CBF-QP Safety Filter:** `CBFSafetyFilter.filter_velocity()` is invoked in `UAVTaskEnv._physics()` prior to kinematic integration.

## 5. Statistically Validated Results
- **30-Seed S0 & S4 Comparison (`E0`, `E4`, `E7`, `E9`):**
  - `E0_baseline`: 97.50% completion, 3.96% duplicate-event rate (S0); 92.47% completion, 3.91% duplicate-event rate (S4).
  - Completion differences for `E4` (+0.95 pp S0, -0.46 pp S4), `E7` (+0.85 pp S0, -0.69 pp S4), and `E9` (+0.94 pp S0, -0.38 pp S4) are **not statistically significant** (Wilcoxon signed-rank, Holm-adjusted $p \ge 0.6777$).
  - Aggregate duplicate-event rates for `E4` (+8.25 pp S0, +9.86 pp S4), `E7` (+8.80 pp S0, +11.94 pp S4), and `E9` (+10.25 pp S0, +10.95 pp S4) are **statistically significantly higher** than `E0_baseline` (Holm-adjusted $p \le 0.000559$, Cohen's $d \in [0.9976, 1.2964]$).
- **CBF-QP Operational Comparison (10 seeds, S4):** 94.35% completion (`cbf_enabled=True`) vs. 94.89% (`cbf_enabled=False`), Holm-adjusted $p=1.0$. Collision counts and minimum inter-UAV separation were not logged in `cbf_comparison.csv`.
- **Packet-Loss Sweep (10 seeds):** `E0_baseline` achieves 98.02%, 97.73%, and 98.27% completion across `loss_prob` $\in \{0.0, 0.2, 0.4\}$.
- **Preliminary Scalability (10 seeds, S4):** `E0_baseline` completion declines from 94.35% (`6u_16t`, 0.86s) to 79.65% (`8u_24t`, 1.07s), 77.48% (`12u_32t`, 1.85s), and 75.02% (`16u_48t`, 2.84s).

## 6. Conclusion & Limitations
`E0_baseline` is the strongest operational baseline among the evaluated configurations based on its statistically significant advantage in aggregate duplicate-event control, while `E4` exhibits numerically higher (statistically nonsignificant) nominal completion. Key limitations include eventual consistency under partitions, unlogged collision/separation metrics in `cbf_comparison.csv`, preliminary 10-seed scalability evidence, and lack of isolated component-wise causal ablations.
