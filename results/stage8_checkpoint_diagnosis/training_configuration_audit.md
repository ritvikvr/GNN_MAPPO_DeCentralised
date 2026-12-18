# Stage 8 — Training vs. Evaluation Configuration Audit

| Field | Original Checkpoint (`best_gatv2_mappo.pt`) | Stage 7 Evaluation (`Config()`) | Status |
|---|---|---|---|
| `env.n_uavs` | `15` | `6` | `MISMATCH` |
| `env.n_tasks` | `45` | `16` | `MISMATCH` |
| `env.n_bases` | `2` | `1` | `MISMATCH` |
| `env.arena` | `1000.0` | `500.0` | `MISMATCH` |
| `model.actor_type` | `gnn` (GATv2, `hidden=128, layers=2, heads=4`) | `gnn` (merged from checkpoint) | `MATCH` |
| `coord` | `None` (not saved in checkpoint dict) | `CoordConfig()` | `UNKNOWN` |
| `comm.loss_prob` | `0.05` | `0.05` (S0) / `0.35` (S4) | `MATCH` (S0) |
