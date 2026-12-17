# Safety and Liveness Analysis (WP4)

- **Safety (Empirical + Structural)**: Local execution safety is enforced at `_arrive()`. Global mutual exclusion during network partitions is **not** claimed; instead, the protocol guarantees **eventual reservation consistency** once connectivity is restored and `merge_claims()` / `receive_claim()` processes peer states.
- **Liveness**: When an owner fails and silence exceeds `neighbor_timeout`, `detect_stale_reservations()` purges the claim and emits `lease_expired`, making the task eligible for reassignment if a feasible UAV remains.
- **Distinction**: Unit and property-based tests provide empirical invariant verification under tested fault-injection schedules, not a mechanized theorem-prover proof.
