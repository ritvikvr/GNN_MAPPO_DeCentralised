# Stage 5.3 — Corrected E7 S0 Behavioral Equivalence Audit

## 1. RNG-Controlled Equivalence Result
When `random.seed(0)`, `np.random.seed(0)`, and `torch.manual_seed(0)` are reset before each `evaluate_method()` call on seeds `2000000`–`2000002` in **S0_nominal**:
- **`E6` (`reliability_adaptive_e7=False`)**: `comp = [1.0, 1.0, 1.0]`, `yields = [22.0, 20.0, 16.0]`
- **`Corrected E7` (`reliability_adaptive_e7=True`)**: `comp = [1.0, 1.0, 1.0]`, `yields = [22.0, 20.0, 16.0]`
- **Bit-for-bit identical? `True`**

## 2. Root-Cause Classification
- **A. Confirmed Implementation Bugs**: **None** in `E7` S0 gating (`loss_prob <= 0.15` is strictly inactive).
- **B. Genuine Stochastic Variation**: The earlier discrepancy in Stage 5.2 (`[24, 24, 11]` vs `[116, 96, 78]`) was caused by `evaluate_method()` not resetting `torch.manual_seed` between consecutive runs, shifting `ActorPolicy`'s action-sampling RNG stream.

## 3. Recommendation
`Corrected E7` is **bit-for-bit identical** to `E6` in S0 when RNG is controlled, and is **ready for the full 30-seed benchmark**.
