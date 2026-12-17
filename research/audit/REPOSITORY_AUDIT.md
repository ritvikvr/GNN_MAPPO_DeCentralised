# Repository Audit

**Repository**: `ritvikvr/GNN_MAPPO_DeCentralised`  
**Audit Date**: 2026-12-17  

## 1. Directory Structure
- `src/uav_allocation/algorithms/`: `mappo.py`, `trainer.py`, `rollout.py`, `rollout_buffer.py`, `behavior_cloning.py`
- `src/uav_allocation/models/`: `graph_actor.py` (heterogeneous GATv2 actor), `centralized_critic.py`, `temporal_memory.py`
- `src/uav_allocation/graph/`: `graph_builder.py`, `features.py`, `observations.py`
- `src/uav_allocation/coordination/`: `reservations.py`, `protocol.py`, `conflict_resolution.py`
- `src/uav_allocation/safety/`: `feasibility.py`, `cbf.py`, `fallback.py`
- `src/uav_allocation/environment/`: `simulator.py`, `communication.py`, `dynamics.py`, `task.py`, `uav.py`
- `src/uav_allocation/baselines/`: `cbba.py` (CBBA, CBBA_ETC, ACBBA, QianFuOneShotLease), `greedy_auction.py`, `hungarian.py`, `nearest.py`
- `tests/`: 8 test modules (53 tests total at baseline)

## 2. Identified Centralized Dependencies & Defects
1. **Global Partition Healing Trigger (`protocol.py`)**: `CoordinationLayer.begin_step()` currently checks `self.comm.partition_active(t)` (`_was_partitioned`), which is a global simulator oracle rather than local neighbour-reappearance detection. **To be fixed in WP3**.
2. **Post-Integration CBF Filtering (`simulator.py`)**: `UAVTaskEnv._physics()` currently calls `move_towards()` (which already integrates `u.pos`) *before* `self.cbf.filter_velocity()`, and does not pass dynamic obstacles. **To be fixed in WP2**.
3. **Wind-Free En-Route Recheck (`simulator.py`)**: `_recheck_en_route()` uses `nominal_travel_energy()` without `self.wind.vec`. **To be fixed in WP2**.
4. **Local Clock-Skew Sensitivity (`reservations.py`)**: `tick()` compares `t - o.timestamp >= eff_window` and `t > c.expiry` against `res.timestamp` which can be skewed. **To be fixed in WP3**.
