# Stage 5.12 — E9 Versioned Mobility-Aware Reservation Prototype Report

## 1. Files Modified & Created
- [`src/uav_allocation/config.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/config.py): Added `mobility_aware_e9: bool = False`.
- [`src/uav_allocation/coordination/reservations.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/coordination/reservations.py): Added `j_stamped`, `remaining_eta`, `estimated_energy_cost`, `evaluation_step` to `Reservation`; added `compute_mobility_cost()` with `NaN`/`inf` rejection; fixed `receive_claim()` so `EXECUTING` claims are never popped on `res.version > cur_epoch`.
- [`src/uav_allocation/coordination/conflict_resolution.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/coordination/conflict_resolution.py): Added `mobility_priority_key()` and `mobility_winner()`.
- [`src/uav_allocation/coordination/protocol.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/coordination/protocol.py): Passed `use_mobility_key=self.cc.mobility_aware_e9` to `receive_claim()`.
- [`tests/test_e9_mobility_reservation.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/tests/test_e9_mobility_reservation.py): **4/4 passed** in 0.04s.

## 2. Deterministic 1-Seed Smoke Test (`2000000`, S0)
- `E9=False`: `comp = 1.0000`, `dup = 0.1579`, `yields = 22.0`
- `E9=True`: `comp = 1.0000`, `dup = 0.1579`, `yields = 22.0`

## 3. Recommendation for Stage 5.13
**Ready for Stage 5.13 30-seed benchmarking** (E9 enabled vs E7/E0 under S0 and S4).

*Stopped after implementation, testing, and reporting.*
