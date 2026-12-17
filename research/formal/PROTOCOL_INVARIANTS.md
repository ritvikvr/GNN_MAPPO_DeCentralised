# Protocol Invariants (WP4)

1. **Stale-Update Safety**: For any task $T$ and replica $i$, if $r_{\text{new}}$ has `version < epoch_i(T)` or `sequence_number < stored.sequence_number` (same owner/version), `receive_claim()` returns `Outcome.STALE` and does not overwrite `claims[T]`.
2. **Local Execution Safety**: `UAVTaskEnv._arrive()` enforces `tab.own is not None and tab.own.task_id == task.id and tab.own.version >= tab.epoch(task.id)` before entering `EXECUTING`.
3. **Tombstone Preservation**: Once `tid in tab.done`, any live claim for `tid` returns `Outcome.DONE` and cannot resurrect `claims[tid]`.
4. **Idempotency**: Duplicate `msg_id` delivery for live claims returns `Outcome.DUPLICATE` without mutating state.
