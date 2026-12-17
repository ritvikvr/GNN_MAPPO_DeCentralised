# Stage 5.11 — Final E9 Protocol Specification & Distributed Execution Safety

## 1. Execution Ownership Under Partitions & Operating Modes
- **Current Simulator**: During a partition, UAV 1 and UAV 2 can both locally confirm the same task, but `UAVTaskEnv._arrive()` enforces arrival-time resource checking (`task.status == IN_PROGRESS` or `terminal` → `_abort_duplicate()`), keeping simultaneous `EXECUTING` (`duplicate_executions`) at **0.0**.
- **Recommended Mode**: **Mode A (Availability-Oriented Mode)** with arrival-time resource validation and post-partition reconciliation—appropriate for decentralized UAVs under intermittent communication where blocking all execution during partitions would collapse mission completion.
- **Explicit Guarantee**: **Eventual reservation consistency** upon reconnection, not instantaneous global mutual exclusion during partitions.

## 2. Final Message Schema & Mobility Snapshot
Extend `Reservation` (`@dataclass(frozen=True)`) with:
- `res_uid: str` (`f"{uav_id}:{task_id}:{version}"`), `version: int`, `sequence_number: int`, `msg_id: int`
- `j_stamped: float` (immutable mobility cost computed at `evaluation_step`), `remaining_eta: float`, `estimated_energy_cost: float`, `evaluation_step: int`

## 3. Corrected Arbitration Key
$$K_{\text{mob}}^{\text{fixed}}(r) = \big(\mathbf{1}[\text{status} == \text{EXECUTING}],\; \text{version},\; \text{status},\; -\text{round}(\text{j\_stamped}, 6),\; \text{round}(\text{bid}, 6),\; -\text{uav\_id},\; \text{res\_uid}\big)$$

## 4. Formal Invariants
1. `EXECUTING` claims cannot be displaced by ordinary claims at any replica that has received them *(structural)*.
2. Older `sequence_number` cannot overwrite newer snapshots for the same `res_uid` *(structural)*.
3. Completed tasks (`tid in done`) cannot be resurrected *(structural)*.
4. Identical valid claim sets produce identical winners *(structural)*.
5. `j_stamped` is identical across all replicas *(structural)*.
6. Eventual convergence holds when connectivity resumes and anti-entropy delivers live claims *(environmental assumption)*.

## 5. Final Recommendation
**`READY FOR E9 PROTOTYPE`**

*Specification complete. No source code was modified and no benchmark was run.*
