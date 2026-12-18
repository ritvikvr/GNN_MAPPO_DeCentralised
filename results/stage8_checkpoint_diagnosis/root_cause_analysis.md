# Stage 8 — Root-Cause Analysis

## Earliest Failure Point
The pipeline passes **Observation -> Graph construction -> GATv2 actor -> Action selection** (`45 TASK`, `103 WAIT`, `5 RETURN` actions in the first 50 steps; `69` commitments over 300 steps), and fails at **Task Execution / Completion**:
- `env.m["yields"] = 105.0`
- All 16 tasks end in `EXPIRED` (`0.00%` weighted completion).

## Conclusion
Even when evaluated under its **own** saved `orig_cfg` (`15u/45t/2b/1000m`), or with `no_protocol=True, no_comm_gate=True`, or using `checkpoints/trained/best.pt`, `gnn_mappo` scores `0.00%` weighted completion. The checkpoint is **genuinely ineffective / collapsed** and requires retraining on separate training/validation seeds (preserving `2000000–2000029` as held-out test seeds).
