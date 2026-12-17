# Stage 5.23 — Component-Wise Ablation & Causal Attribution Audit

## 1. Configuration Comparison Table
| Component | E0_baseline | E4_confidence_weighted | E7_corrected | E9_mobility_aware |
|---|---|---|---|---|
| Deterministic baseline arbitration | Yes | Yes | Yes | Yes |
| Confidence-weighted arbitration | No | Yes | Yes | Yes |
| Reliability-adaptive lease/threshold scaling | No | No | Yes | Yes |
| Mobility-aware arbitration (`j_stamped`) | No | No | No | Yes |
| Epoch/version fencing & 8-step yield cooldown | Yes | Yes | Yes | Yes |

## 2. Comparative Evaluation vs. Causal Attribution
- `E0`, `E4`, `E7`, and `E9` are **comparative evaluations** of complete configurations.
- Individual components (reliability-aware attention, communication gating, epoch/version fencing, wind-aware energy feasibility) were not independently ablated under the Stage 5.17 30-seed RNG-controlled protocol; therefore, their individual causal contributions are **not** isolated in the Stage 5.23 statistical claims.
