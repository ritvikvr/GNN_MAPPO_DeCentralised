# Stage 5.15 — Actual Mobility Inputs Integration & E9 Validation Report

## 1. Placeholder Defect Fixed
- Replaced constant placeholders (`remaining_eta=10.0, estimated_energy_cost=5.0`) in `CoordinationLayer.request()` (`protocol.py`) with actual per-UAV, per-task `float(feas.eta[0])`, `float(feas.e_travel[0])`, and `float(u.capacity)` passed from `FeasibilityChecker.check()` in `simulator.py`.

## 2. Files Modified
- [`src/uav_allocation/environment/simulator.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/environment/simulator.py): Passed `remaining_eta`, `estimated_energy_cost`, and `capacity` at all 3 `self.coord.request()` call sites.
- [`src/uav_allocation/coordination/protocol.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/src/uav_allocation/coordination/protocol.py): `CoordinationLayer.request()` computes `j_stamped` from actual inputs when `mobility_aware_e9=True`.
- [`tests/test_e9_mobility_reservation.py`](file:///Users/ritvik/Desktop/GNN_MAPPO_DeCentralised/tests/test_e9_mobility_reservation.py): Added `test_actual_mobility_inputs_from_feasibility_checker()`.

## 3. Four Deterministic Smoke Tests (Seed `2000000`, RNG-Controlled)
- `S0 E9=False`: `comp=1.0000`, `dup=0.1579`, `yields=22.0`, `energy=6.47`, `bytes=39,586`
- `S0 E9=True`: `comp=1.0000`, `dup=0.1111`, `yields=29.0`, `energy=6.17`, `bytes=40,461`
- `S4 E9=False`: `comp=0.9412`, `dup=0.1364`, `yields=16.0`, `energy=8.43`, `bytes=25,585`
- `S4 E9=True`: `comp=0.9412`, `dup=0.1364`, `yields=16.0`, `energy=8.43`, `bytes=25,585`

## 4. Recommendation for Stage 5.16
Ready for the 30-seed Stage 5.16 benchmark comparing `E0`, `E7`, and actual-mobility `E9` under S0 and S4.
