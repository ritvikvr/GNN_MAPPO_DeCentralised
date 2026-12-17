# Protocol State Transition Table (WP3)

| Current State | Event | Guard | Next State | Action |
| :--- | :--- | :--- | :--- | :--- |
| `IDLE` | `request(tid)` | not in `yield_cooldown` | `PROVISIONAL` | Broadcast `REQUEST` |
| `PROVISIONAL` | `tick(t)` | `t - ts >= eff_window` & `link_ok` | `CONFIRMED` | Broadcast `CONFIRMED` |
| `PROVISIONAL` | `tick(t)` | `t >= expiry` | `IDLE` | Emit `abandon` |
| `CONFIRMED` | `_arrive()` | `own.version >= epoch(tid)` | `EXECUTING` | Broadcast `EXECUTING` |
| `PROVISIONAL`/`CONFIRMED` | `receive_claim(res)` | `winner(ex, res) is res` | `IDLE` | `yield_cooldown[tid] = t + cooldown_steps` |
| `EXECUTING` | `detect_stale(t)` | `owner in confirmed_failed_uavs` | `RELEASED` | Emit `lease_expired` |
