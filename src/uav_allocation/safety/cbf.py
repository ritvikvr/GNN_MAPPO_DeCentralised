"""Velocity-aware Control Barrier Function (CBF) safety filter for multi-UAV collision avoidance.

Retains the existing altitude corridor deconfliction as a separate layer and provides
a 2D/3D velocity-level Quadratic Program (QP) safety filter:
    min_{u} ||u - u_nom||^2
    s.t.  2 (p_i - p_j)^T (u - u_j) + gamma * (||p_i - p_j||^2 - d_min^2) >= 0
          ||u|| <= v_max
If the QP is infeasible, an explicit emergency separation fallback is invoked and logged.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize


@dataclass
class DynamicObstacle:
    pos: np.ndarray
    vel: np.ndarray
    radius: float

    def step(self, dt: float) -> None:
        self.pos = self.pos + self.vel * dt


@dataclass
class CBFMetrics:
    min_inter_uav_dist: float = float("inf")
    collisions: int = 0
    near_collisions: int = 0
    cbf_interventions: int = 0
    qp_infeasible: int = 0
    control_deviations: List[float] = field(default_factory=list)


class CBFSafetyFilter:
    """Pairwise and dynamic-obstacle CBF-QP velocity filter."""

    def __init__(
        self,
        d_min: float = 15.0,
        gamma: float = 1.0,
        v_max: float = 20.0,
        near_collision_mult: float = 1.5,
    ):
        self.d_min = float(d_min)
        self.gamma = float(gamma)
        self.v_max = float(v_max)
        self.near_collision_dist = float(d_min * near_collision_mult)
        self.metrics = CBFMetrics()

    def filter_velocity(
        self,
        ego_pos: np.ndarray,
        u_nom: np.ndarray,
        nbr_positions: Sequence[np.ndarray],
        nbr_velocities: Sequence[np.ndarray],
        obstacles: Sequence[DynamicObstacle] = (),
        v_max: float | None = None,
    ) -> Tuple[np.ndarray, bool]:
        """Return (u_safe, intervened). Invokes emergency fallback if QP is infeasible."""
        vmax = float(v_max if v_max is not None else self.v_max)
        u_nom = np.asarray(u_nom, dtype=np.float64)
        ego_pos = np.asarray(ego_pos, dtype=np.float64)

        constraints = []
        active_threats: List[Tuple[np.ndarray, float]] = []

        for p_j, u_j in zip(nbr_positions, nbr_velocities):
            dp = ego_pos - np.asarray(p_j, dtype=np.float64)
            dist = float(np.linalg.norm(dp))
            self.metrics.min_inter_uav_dist = min(self.metrics.min_inter_uav_dist, dist)
            if dist < self.d_min:
                self.metrics.collisions += 1
            elif dist < self.near_collision_dist:
                self.metrics.near_collisions += 1

            if dist < 3.0 * self.d_min:
                h = dist ** 2 - self.d_min ** 2
                u_j_arr = np.asarray(u_j, dtype=np.float64)
                active_threats.append((dp, h))
                constraints.append({
                    "type": "ineq",
                    "fun": lambda u, dp=dp, uj=u_j_arr, h=h: 2.0 * float(np.dot(dp, u - uj)) + self.gamma * h,
                })

        for obs in obstacles:
            dp = ego_pos - np.asarray(obs.pos, dtype=np.float64)
            d_safe = self.d_min * 0.5 + float(obs.radius)
            dist = float(np.linalg.norm(dp))
            if dist < 3.0 * d_safe:
                h = dist ** 2 - d_safe ** 2
                v_o = np.asarray(obs.vel, dtype=np.float64)
                active_threats.append((dp, h))
                constraints.append({
                    "type": "ineq",
                    "fun": lambda u, dp=dp, vo=v_o, h=h: 2.0 * float(np.dot(dp, u - vo)) + self.gamma * h,
                })

        if not constraints:
            return u_nom, False

        # Velocity magnitude constraint: v_max^2 - ||u||^2 >= 0
        constraints.append({
            "type": "ineq",
            "fun": lambda u: vmax ** 2 - float(np.dot(u, u)),
        })

        res = minimize(
            lambda u: float(np.sum((u - u_nom) ** 2)),
            x0=u_nom.copy(),
            method="SLSQP",
            constraints=constraints,
            options={"ftol": 1e-6, "maxiter": 50},
        )

        if res.success and np.all(np.isfinite(res.x)):
            u_safe = np.asarray(res.x, dtype=np.float64)
            dev = float(np.linalg.norm(u_safe - u_nom))
            if dev > 1e-4:
                self.metrics.cbf_interventions += 1
                self.metrics.control_deviations.append(dev)
            return u_safe, dev > 1e-4

        # Emergency fallback: prioritize safe separation away from nearest threat
        self.metrics.qp_infeasible += 1
        self.metrics.cbf_interventions += 1
        repulse = np.zeros_like(u_nom)
        for dp, _ in active_threats:
            nrm = float(np.linalg.norm(dp))
            if nrm > 1e-6:
                repulse += dp / (nrm ** 2)
        rnrm = float(np.linalg.norm(repulse))
        u_fb = (repulse / rnrm) * vmax if rnrm > 1e-6 else np.zeros_like(u_nom)
        self.metrics.control_deviations.append(float(np.linalg.norm(u_fb - u_nom)))
        return u_fb, True
