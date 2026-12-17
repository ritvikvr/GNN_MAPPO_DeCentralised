# Stage 5.22.1 — CBF-QP Safety Claim Audit

## 1. Source Code Integration (`src/uav_allocation/environment/simulator.py`)
- At `line 402` inside `UAVTaskEnv._physics()`, the simulator invokes:
  `u_safe, _ = self.cbf.filter_velocity(u.pos, u_nom, nbr_pos, nbr_vel, obstacles=self.obstacles, v_max=u.speed)`
- The filtered velocity `u_safe` is passed directly to the kinematic position integration step.

## 2. Experiment Output Audit (`results/adaptive_reservation_stage5_20/cbf_comparison.csv`)
- `cbf_comparison.csv` (10 seeds under S4) records `weighted_completion_rate`, `duplicate_rate`, `energy_per_task`, `bytes_per_uav_min`, and `safety_overrides`, but does **not** log `collision_count`, `min_inter_uav_separation`, or `qp_infeasibility_count`.
- Therefore, claiming "zero observed collisions" or "formal collision-free guarantees" from `cbf_comparison.csv` alone is **unsupported**.# Stage 5.22.1 — CBF-QP Safety Claim Audit

## 1. Source Code Integration (`src/uav_allocation/environment/simulator.py`)
- At `line 402` inside `UAVTaskEnv._physics()`, the simulator invokes:
  `u_safe, _ = self.cbf.filter_velocity(u.pos, u_nom, nbr_pos, nbr_vel, obstacles=self.obstacles, v_max=u.speed)`
- The filtered velocity `u_safe` is passed directly to the kinematic position integration step.

## 2. Experiment Output Audit (`results/adaptive_reservation_stage5_20/cbf_comparison.csv`)
- `cbf_comparison.csv` (10 seeds under S4) records `weighted_completion_rate`, `duplicate_rate`, `energy_per_task`, `bytes_per_uav_min`, and `safety_overrides`, but does **not** log `collision_count`, `min_inter_uav_separation`, or `qp_infeasibility_count`.
- Therefore, claiming "zero observed collisions" or "formal collision-free guarantees" from `cbf_comparison.csv` alone is **unsupported**.

## 3. Corrected Manuscript Description
- **Selected Description (Option A):** *"Integrated and empirically evaluated CBF-QP safety filter."*
- All claims of "zero observed collisions" or "collision-free execution" are removed from the Abstract, Results, Discussion, and Conclusion, and replaced with the measured operational impact under S4: `94.35%` completion (`cbf_enabled=True`) vs. `94.89%` (`cbf_enabled=False`), `4.56%` vs. `4.31%` duplicate-event rate, and `7.38` vs. `6.90` J/task.


## 3. Corrected Manuscript Description
- **Selected Description (Option A):** *"Integrated and empirically evaluated CBF-QP safety filter."*
- All claims of "zero observed collisions" or "collision-free execution" are removed from the Abstract, Results, Discussion, and Conclusion, and replaced with the measured operational impact under S4: `94.35%` completion (`cbf_enabled=True`) vs. `94.89%` (`cbf_enabled=False`), `4.56%` vs. `4.31%` duplicate-event rate, and `7.38` vs. `6.90` J/task.
