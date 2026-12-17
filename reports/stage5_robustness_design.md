# Stage 5 — Robustness Root-Cause Analysis & E7 Design Report

## 1. Phase 1 & 2: Seed-Level Root-Cause & Interaction Analysis (S4, 30 Seeds)
From `results/adaptive_reservation_stage4/episodes.csv`:
- `E3_adaptive_lease` alone (**92.47%**, dup **3.91%**, `15.5` yields) and `E4_confidence_weighted` alone (**92.47%**, dup **3.91%**, `15.5` yields) perform identically to `E0_baseline`.
- Combining `adaptive_lease + confidence_weighted` in `E5` / `E6` under S4 (35% packet loss, 1–4 step delay, partitions) causes **yields to jump 4×** (`63.3` vs. `15.5`), **duplicate rate to jump 8×** (`31.08%` vs. `3.91%`), and **completion to drop by −14.81 pp** (`77.66%` vs. `92.47%`).
- **Mechanism**: Under high `loss_prob = 0.35`, `compute_adaptive_lease()` shortens the initial lease toward `L_min = 6`, while `confidence_weighted_utility()` compresses bid differences (`wb = 0.40`), causing more frequent lease expiries and tie-break flips during delayed/lossy renewals.

---

## 2. Phase 3: Proposed `E7` Reliability-Adaptive Reservation Controller
To recover S4 completion without sacrificing S0 nominal efficiency:
1. **Reliability-Aware Lease Floor**: Scale `L_min_eff = max(lease_min, int(ceil(2 * delay_max + 2)))` when `loss_prob > 0.15` so leases cannot expire before a renewal round-trip completes.
2. **Reliability-Gated Challenge Threshold**: Scale challenge hysteresis by channel uncertainty $\delta_{\text{eff}} = \delta_{\text{hyst}} \cdot (1 + 2 \cdot \text{loss\_prob})$, preventing noisy challenges under high packet loss while allowing beneficial challenges in nominal conditions.
3. **Incumbent Protection**: Preserve `EXECUTING` owner protection and `8`-step `yield_cooldown`.

**Assumptions & Invariants**:
- Preserves E0–E6 definitions unchanged.
- Preserves decentralized execution (uses only local `mc.loss_prob` / `mc.delay_max` link estimates).
- Maintains eventual reservation consistency upon reconnection.

*Stopped before implementation for your review and approval to implement `E7` and run Phase 5.*
