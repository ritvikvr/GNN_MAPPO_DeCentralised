# Implementation Changelog (WP1–WP7)

- `src/uav_allocation/environment/simulator.py`: Pre-integration CBF-QP velocity filtering with dynamic obstacles, wind-aware `_recheck_en_route()`, and executor-side fencing.
- `src/uav_allocation/coordination/protocol.py`: Replaced `alive` oracle with heartbeat-timeout detection; replaced global `_was_partitioned` oracle with local neighbour-reappearance reconciliation.
- `src/uav_allocation/coordination/reservations.py`: Added `res_uid`, `sequence_number`, `merge_claims()`, and `EXECUTING` owner protection.
- `src/uav_allocation/coordination/conflict_resolution.py`: Canonical total order `(version, status, bid, -uav_id)`.
- `tests/`: Added `test_reservation_properties.py`, `test_clock_skew.py`, `test_partition_reconciliation.py`, `test_message_ordering.py`.
- `research/`: Added complete WP1–WP7 audit, safety, protocol, formal, literature, and reproducibility documentation.
