# Stage 5.22.1 — Literature Gap Correction

## 1. Novelty Verdict
Per Stage 5.21 (`reports/adaptive_reservation_stage5_21/research_novelty_audit.md`), the novelty verdict remains:
**`NOVELTY PARTIALLY SUPPORTED`**

## 2. Positioning Beyond CBBA / ACBBA / MAPPO
In addition to foundational baselines (CBBA, ACBBA, MAPPO), the manuscript positions the work relative to:
1. **Graph-based MARL / GATv2 for multi-agent coordination** (attention over heterogeneous agent-task-base graphs).
2. **Communication-aware MARL under packet loss and delays** (reliability-biased attention `comm_beta * log(reliability)` and communication gating).
3. **Distributed lease-based task reservations** (eventual consistency with epoch/version fencing and yield cooldown).
4. **CBF-QP safety filtering** (pre-integration velocity projection).

The contribution lies in the **integrated, empirically audited system** and the **rigorous negative-result characterization** of adaptive reservation extensions (E4, E7, E9) under combined communication stress, rather than claiming novelty for any single constituent algorithm.
