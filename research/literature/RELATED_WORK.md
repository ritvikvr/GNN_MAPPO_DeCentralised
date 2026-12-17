# Related Work (WP5)

1. **CBBA / ACBBA** (Choi et al., 2009; Johnson et al., 2011): Consensus-based bundle allocation with deterministic conflict resolution; assumes reliable or eventually-consistent broadcast without learned communication gating.
2. **Qian & Fu One-Shot Lease**: Fixed-duration task lease without periodic renewal; achieves strong S4 completion (74.80% in our 20-seed study) when link loss is high, at the cost of no dynamic renewal.
3. **GATv2 & MAPPO** (Brody et al., 2022; Yu et al., 2022): Dynamic graph attention and CTDE multi-agent PPO; established building blocks combined here with reliability-biased attention and reservation control heads.
4. **CBF-QP Safety Filters** (Ames et al., 2017): Velocity/control barrier quadratic programs for collision avoidance; integrated here as a pre-integration velocity filter with repulsive fallback.
