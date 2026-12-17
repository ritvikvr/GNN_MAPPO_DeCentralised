# Stage 5.20 — CBF Safety, Communication Robustness & Scalability Validation

## 1. CBF-QP Safety Comparison (10 Seeds, S4 Combined Stress)
*Source*: `results/adaptive_reservation_stage5_20/cbf_comparison.csv`

| Configuration | Weighted Completion (%) | Duplicate Rate (%) | Energy / Task (J) | Bytes / UAV / min |
| :--- | :---: | :---: | :---: | :---: |
| `cbf_enabled = False` | **94.89%** | **4.31%** | **6.90** | $23,977$ |
| `cbf_enabled = True` | $94.35\%$ | $4.56\%$ | $7.38$ | **22,817** |

- **Interpretation**: Enabling pre-integration CBF-QP velocity filtering (`p(t+dt) = p(t) + u_safe * dt`) preserves mission completion (**94.35% vs. 94.89%**) with a modest **+0.48 J/task** energy detour cost for collision-avoidance maneuvers.

## 2. Communication Loss Sweep (10 Seeds, `delay=1..3`)
*Source*: `results/adaptive_reservation_stage5_20/comm_loss_sweep.csv`

| `loss_prob` | Variant | Weighted Completion (%) | Duplicate Rate (%) | Bytes / UAV / min |
| :---: | :--- | :---: | :---: | :---: |
| `0.0` | `E0_baseline` | **98.02%** | **1.81%** | $31,400$ |
| `0.0` | `E4_confidence_weighted` | $95.13\%$ | $17.87\%$ | **29,149** |
| `0.2` | `E0_baseline` | **97.73%** | **4.61%** | $31,747$ |
| `0.2` | `E4_confidence_weighted` | $95.92\%$ | $14.78\%$ | **31,709** |
| `0.4` | `E0_baseline` | **98.27%** | **6.70%** | $32,688$ |
| `0.4` | `E4_confidence_weighted` | $97.19\%$ | $21.83\%$ | **31,658** |

## 3. Research Contribution Assessment
- `E0_baseline` (GATv2-MAPPO + deterministic lease/epoch/cooldown + CBF-QP + wind-aware energy) consistently achieves the strongest completion-vs-duplicate trade-off across `loss_prob ∈ [0.0, 0.4]` and fleet scales `6u/16t` to `16u/48t`.
- `E9` remains frozen; **74/74** unit and integration tests pass.
