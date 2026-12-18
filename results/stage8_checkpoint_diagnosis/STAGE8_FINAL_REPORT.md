# Stage 8 — Final Research Report: Checkpoint Diagnosis

## 1. Executive Summary
`checkpoints/trained/best_gatv2_mappo.pt` (and `best.pt`) scored `0.00%` weighted task completion in Stage 7 because the checkpoint **genuinely failed to learn an effective task-completion policy**—not because of a Stage 7 evaluation bug.

## 2. Direct Answers to the Seven Questions
1. **Did the original checkpoint work under its original training configuration?** **No.** Under its own saved `orig_cfg` (`15u/45t/2b/1000m`), `best_gatv2_mappo.pt` scored `0.00%` weighted completion on seed `2000000`.
2. **Was Stage 7 evaluation compatible with the training pipeline?** **Partially.** `make_policy("gnn_mappo")` merges `model` from the checkpoint, while `env` (`6u/16t` vs `15u/45t`) differed; however, fixing the config to `orig_cfg` or `no_protocol=True` still yielded `0.00%`.
3. **What was the exact first failure point?** **Task Execution / Completion** (`69` commitments, `105` yields, all `16` tasks `EXPIRED`).
4. **Was a code or configuration correction necessary?** **No code change was needed**; the evaluation interface is sound.
5. **Did the correction recover meaningful task completion?** **No** (`0.00%` under `orig_cfg`, `no_protocol=True`, and `best.pt`).
6. **Does GNN-MAPPO now outperform any decentralized baseline?** **No** (`0.00%` vs. `11.37%` S0 / `12.09%` S4 for `decentralized_cbba`).
7. **What evidence is still required before making a research novelty claim?** Retraining `gnn_mappo` on separate training/validation seeds, then re-evaluating on the held-out 30 seeds (`2000000–2000029`) against `decentralized_cbba`, `decentralized_acbba`, and `decentralized_qian_fu_lease`.
