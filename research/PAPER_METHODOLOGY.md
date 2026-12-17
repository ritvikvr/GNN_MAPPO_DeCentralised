# Paper-Ready Methodology (WP7)

1. **System & Communication Model**: $N$ UAVs, $M$ dynamic tasks, $B$ bases; lossy, delayed, range-limited mesh with outages and partitions.
2. **Heterogeneous GATv2-MAPPO**: Reliability-biased attention $e_{ij} = \text{GATv2}(h_i, h_j, e_{ij}) + \beta \log(r_{ij})$ with 4 policy heads (task, protocol intent, confirmation window, communication gate) trained via CTDE MAPPO.
3. **Fault-Tolerant Lease Protocol**: Canonical ordering $K(r) = (\text{version}, \text{status}, \text{bid}, -\text{uav\_id})$, heartbeat-timeout failure detection, `EXECUTING` owner protection, 8-step `yield_cooldown`, and decentralized neighbour-reappearance reconciliation.
4. **Safety**: Wind-aware full-mission energy feasibility and pre-integration CBF-QP velocity filtering $p_i(t+\Delta t) = p_i(t) + u_{\text{safe}}\Delta t$.
