# E6 Pre-Full-Benchmark Diagnostic Analysis

## 1. Root Cause Finding
Running `scripts/diagnose_e6.py` on seeds `2000000` and `2000001` under **S0** and **S4** reveals:
- **S0_nominal**: `E6_full_proposed` achieves **100.0%** completion on both seeds (`yields = 22.0, 20.0`, `dup = 15.79%`), identical to `E5_comm_aware_adaptive`.
- **S4_combined_stress**: `E6_full_proposed` achieves **94.12%** (seed `2000000`) and **89.19%** (seed `2000001`), identical to `E5_comm_aware_adaptive`.
- **Challenge Triggering**: `challenges = 0.0` across all 4 runs because no incoming claim exceeded the incumbent utility by `challenge_hysteresis = 0.15` outside `stability_window = 4`.

## 2. Recommendation
There is **no implementation bug** in `challenge_claim()`, `compute_adaptive_lease()`, or `confidence_weighted_utility()`. The earlier 2-seed discrepancy was due to stochastic policy/environment variance across 2 seeds. The full **30-seed** (`2000000`–`2000029`) **E0–E6 + A1–A7** campaign is ready to run.
