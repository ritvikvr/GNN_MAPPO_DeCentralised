# CBF-QP Safety Validation (WP2)

## 1. Pre-Integration Sequence
In `src/uav_allocation/environment/simulator.py:_physics()`, when `cfg.safety.cbf_enabled` is `True`:
1. Nominal velocity $u_{\text{nom}}$ is computed from `task.pos - u.pos`.
2. `self.cbf.filter_velocity(u.pos, u_nom, nbr_pos, nbr_vel, obstacles=self.obstacles, v_max=u.speed)` solves the QP:
   $$\min_{u} \|u - u_{\text{nom}}\|^2 \quad \text{s.t.} \quad 2(p_i - p_j)^T(u - u_j) + \gamma(\|p_i - p_j\|^2 - d_{\min}^2) \ge 0,\; \|u\| \le v_{\max}$$
3. Position is integrated using the filtered velocity: $p_i(t + \Delta t) = p_i(t) + u_{\text{safe}} \Delta t$.
4. Energy consumption is computed consistently from $\|u_{\text{safe}}\|$.
5. Dynamic obstacles (`self.obstacles`) are stepped and passed into `filter_velocity()`.
6. If the QP is infeasible, `CBFSafetyFilter` invokes the repulsive emergency separation fallback and increments `cbf_qp_infeasible`.
