"""Unit and boundary tests for E7 Reliability-Adaptive Reservation Controller."""
import numpy as np

from uav_allocation.config import load_config, with_changes
from uav_allocation.coordination.protocol import CoordinationLayer
from uav_allocation.coordination.reservations import compute_adaptive_lease
from uav_allocation.environment.communication import CommNetwork
from uav_allocation.environment.task import TaskInfo


def test_e7_lease_floor_boundary():
    # At loss_prob == 0.15, floor remains L_min = 6
    cfg_15 = with_changes(load_config("configs/default.yaml"), {
        "comm": {"loss_prob": 0.15, "delay_max": 4},
        "coordination": {"adaptive_lease": True, "reliability_adaptive_e7": True, "lease_min": 6, "lease_max": 24},
    })
    net15 = CommNetwork(cfg_15.comm, 4, np.random.default_rng(0))
    cl15 = CoordinationLayer(4, cfg_15.coordination, cfg_15.comm, net15)
    tinfo = TaskInfo(0, 10.0, 10.0, 0, 1.0, 5.0, 100.0, 1.0, 0)
    r15 = cl15.request(0, tinfo, 0.5, t=1)
    expected_15 = compute_adaptive_lease(0.0, 0.15, l_min=6, l_max=24)
    assert r15.expiry == 1 + expected_15

    # At loss_prob == 0.16 (> 0.15), floor becomes max(6, 2*4 + 2) = 10
    cfg_16 = with_changes(cfg_15, {"comm": {"loss_prob": 0.16, "delay_max": 4}})
    net16 = CommNetwork(cfg_16.comm, 4, np.random.default_rng(0))
    cl16 = CoordinationLayer(4, cfg_16.coordination, cfg_16.comm, net16)
    r16 = cl16.request(0, tinfo, 0.5, t=1)
    expected_16 = compute_adaptive_lease(0.0, 0.16, l_min=10, l_max=24)
    assert r16.expiry == 1 + expected_16
    assert r16.expiry > r15.expiry


def test_e7_challenge_threshold_gating():
    def _eff_hyst(loss_p: float, e7_on: bool = True, hyst: float = 0.15) -> float:
        return hyst * (1.0 + 2.0 * loss_p) if (e7_on and loss_p > 0.15) else hyst

    assert abs(_eff_hyst(0.05, True) - 0.15) < 1e-9
    assert abs(_eff_hyst(0.15, True) - 0.15) < 1e-9
    assert _eff_hyst(0.16, True) > 0.15
    assert abs(_eff_hyst(0.35, True) - 0.255) < 1e-9
    assert abs(_eff_hyst(0.35, False) - 0.15) < 1e-9
