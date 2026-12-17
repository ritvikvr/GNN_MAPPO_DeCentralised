# Reservation Protocol Specification (WP3)

## 1. Logical Identity vs. Time
Each `Reservation` separates:
- `res_uid` (`f"{uav_id}:{task_id}:{version}"`): persistent reservation identity across renewals.
- `version` / `generation`: monotonic per-task epoch.
- `sequence_number`: monotonic per-reservation renewal counter.
- `msg_id`: unique message identifier.
- `timestamp`, `expiry`: local discrete step timestamps for timeout measurement.

## 2. Canonical Conflict Ordering
All replicas arbitrate conflicting claims using one canonical total order in `conflict_resolution.py:priority_key(r)`:
$$K(r) = (\text{version}, \text{status}, \text{round}(\text{bid}, 6), -\text{uav\_id})$$
