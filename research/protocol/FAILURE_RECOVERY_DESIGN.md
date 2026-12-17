# Failure & Recovery Design (WP3)

## 1. Heartbeat-Timeout Failure Detection
- `CoordinationLayer` tracks `_last_heard[uid][peer]` from received `HEARTBEAT` messages (no `alive` oracle).
- A peer is added to `confirmed_failed_uavs` only after silence exceeds `neighbor_timeout`.

## 2. Executing-Owner Protection
- `LocalReservationTable.detect_stale_reservations(t)` does **not** release an `EXECUTING` reservation solely on lease expiry unless `c.uav_id in self.confirmed_failed_uavs`.

## 3. Decentralized Partition Reconciliation
- Each UAV tracks `_prev_nbrs[uid]` locally. When `cur_nbrs - _prev_nbrs[uid]` is non-empty, it immediately unicasts/multicasts `live_claims()` to the reappeared neighbours.
