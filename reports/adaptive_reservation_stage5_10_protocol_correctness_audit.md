# Stage 5.10 — Versioned Mobility-Aware Protocol Correctness & Convergence Audit

## 1. Phase 1: Counterexamples in Stage 5.9's $K_{\text{mob}}(r)$

### Counterexample A: `version` Before `status` Violates `EXECUTING` Protection
In Stage 5.9, $K_{\text{mob}}(r) = (\text{version}, \text{status}, \dots)$ places `version` **before** `status`.
- **Adversarial Case**: UAV 1 holds `EXECUTING` at `version=0`; UAV 2 (after a partition) issues `PROVISIONAL` at `version=1`.
- **Result under Stage 5.9**: $(1, \text{PROVISIONAL}) > (0, \text{EXECUTING})$ → UAV 1's `EXECUTING` reservation is **displaced**!
- **Corrected Key**: Put `is_executing = int(status == ResStatus.EXECUTING)` **first** (or enforce as a hard guard before `winner()`):
  $$K_{\text{mob}}^{\text{fixed}}(r) = \big(\mathbf{1}[\text{status} == \text{EXECUTING}],\; \text{version},\; \text{status},\; -\text{round}(J_{\text{stamped}}, 6),\; \text{round}(\text{bid}, 6),\; -\text{uav\_id},\; \text{res\_uid}\big)$$

### Counterexample B: `deadline - t` Makes $J(r)$ Receiver-Time-Dependent
In Stage 5.9, $J(r)$ used `deadline - t` where `t` is the receiver's local step. Two replicas receiving the same claim at $t_1 \neq t_2$ compute different $J(r)$ values, breaking order-independence.
- **Fix**: Stamp `J_stamped: float` immutably into `Reservation` at creation/refresh time (`t_eval`), so all receivers compare identical immutable values.

## 2. Formal Invariants
1. **Executing-owner protection**: Guaranteed by structure once `1[status == EXECUTING]` is first in $K_{\text{mob}}^{\text{fixed}}(r)$.
2. **Stale-sequence rejection**: Guaranteed by structure (`sequence_number < stored.sequence_number` → `Outcome.STALE`).
3. **Tombstone preservation**: Guaranteed by structure (`tid in done` → `Outcome.DONE`).
4. **Mobility determinism**: Guaranteed by structure once `J_stamped` is immutable.
5. **Eventual convergence**: Guaranteed under assumption of eventual connectivity and finite conflicting claim stream.

## 3. Recommendation
**`REVISE PROTOCOL`** — Apply the two structural fixes above (`1[status == EXECUTING]` first in $K_{\text{mob}}^{\text{fixed}}$ and immutable `J_stamped`) before implementing the E9 prototype.

*Audit complete. No code was modified.*
