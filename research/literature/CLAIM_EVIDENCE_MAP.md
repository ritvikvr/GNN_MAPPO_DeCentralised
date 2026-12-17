# Claim–Evidence Map (WP5)

| Claim | Implementation | Experiment | Result | Limitation |
| :--- | :--- | :--- | :--- | :--- |
| 8-step cooldown prevents thrashing | `reservations.py:yield_cooldown` | `results/prioritized_ablations/summary.csv` | **+21.11 pp** in S4 (68.26% vs 47.15%) | Fixed 8-step heuristic |
| Epoch/version fencing blocks stale claims | `reservations.py:receive_claim` | `results/protocol_contribution/summary.csv` | **+12.41 pp** (66.60% vs 54.19%) | Local epoch, not global mutex |
| Reliability-biased GATv2 improves S4 | `graph_actor.py:HeteroLayer` | `results/prioritized_ablations/summary.csv` | **+2.85 pp** (68.26% vs 65.41%) | Uses `sigmoid(eu_uu[..., 0])` |
| Wind-aware energy improves feasibility | `feasibility.py:check` | `results/prioritized_ablations/summary.csv` | **+4.22 pp** (68.26% vs 64.04%) | Assumes constant step wind |
