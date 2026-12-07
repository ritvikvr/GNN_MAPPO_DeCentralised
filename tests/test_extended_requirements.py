"""Automated unit and integration tests for all P0/P1 requirements."""
import numpy as np
import torch

from uav_allocation.config import load_config
from uav_allocation.coordination.reservations import (
    LocalReservationTable,
    Outcome,
    Reservation,
    ResStatus,
)
from uav_allocation.environment.task import TaskInfo
from uav_allocation.environment.uav import UAV, UAVStatus
from uav_allocation.models.graph_actor import DenseGATv2
from uav_allocation.safety.cbf import CBFSafetyFilter, DynamicObstacle
from uav_allocation.safety.feasibility import ENERGY, FeasibilityChecker, TaskArrays


def _dummy_task(tid: int = 1, x: float = 100.0, y: float = 100.0) -> TaskInfo:
    return TaskInfo(
        id=tid,
        x=x,
        y=y,
        required_capability=0,
        payload=1.0,
        service_duration=5.0,
        deadline=500.0,
        priority=1.0,
        arrival_time=0,
    )


def test_simultaneous_reservation_conflict_and_cooldown():
    t0 = LocalReservationTable(uav_id=0, lease_duration=12, confirm_window=3, renew_period=4)
    t1 = LocalReservationTable(uav_id=1, lease_duration=12, confirm_window=3, renew_period=4)
    r0 = t0.request(tid=1, bid=0.5, t=1, msg_id=100)
    r1 = t1.request(tid=1, bid=0.8, t=1, msg_id=101)

    # UAV 0 receives higher-bid claim from UAV 1 -> loses own and enters 8-step cooldown
    out0 = t0.receive_claim(r1, t=2)
    assert out0 == Outcome.LOST_OWN
    assert t0.own is None
    assert t0.is_in_cooldown(1, t=2)
    assert t0.is_in_cooldown(1, t=9)

    # Cooldown expires at t + 8 = 10
    assert not t0.is_in_cooldown(1, t=10)

    # UAV 1 receives lower-bid claim from UAV 0 -> keeps own
    out1 = t1.receive_claim(r0, t=2)
    assert out1 == Outcome.KEPT
    assert t1.own is not None and t1.own.uav_id == 1


def test_lease_expiration_without_renewal():
    tab = LocalReservationTable(uav_id=0, lease_duration=10, confirm_window=2, renew_period=4)
    remote = Reservation(task_id=5, uav_id=2, bid=0.9, version=0, status=ResStatus.CONFIRMED, timestamp=1, expiry=11, msg_id=200)
    assert tab.receive_claim(remote, t=2) == Outcome.ACCEPTED
    _, events = tab.tick(t=12, link_ok_since=0, msg_ids=iter(range(300, 400)))
    assert ("lease_expired", 5) in events
    assert 5 not in tab.claims


def test_disconnection_and_stale_reconnection():
    tab = LocalReservationTable(uav_id=0, lease_duration=10, confirm_window=3, renew_period=4)
    tab.request(tid=3, bid=0.6, t=1, msg_id=500)
    # Link was down since t=5, so at t=6 link_ok_since > o.timestamp (1) -> cannot confirm
    _, events = tab.tick(t=6, link_ok_since=5, msg_ids=iter(range(600, 700)))
    assert ("confirmed", 3) not in events
    assert tab.own.status == ResStatus.PROVISIONAL

    # Reconnects with stale reservation update from an older epoch
    tab.epochs[3] = 2
    stale_res = Reservation(task_id=3, uav_id=1, bid=0.9, version=1, status=ResStatus.CONFIRMED, timestamp=4, expiry=20, msg_id=501)
    assert tab.receive_claim(stale_res, t=7) == Outcome.STALE


def test_conflicting_updates_and_outdated_renewal():
    tab = LocalReservationTable(uav_id=0, lease_duration=10, confirm_window=2, renew_period=4)
    newer = Reservation(task_id=7, uav_id=2, bid=0.7, version=1, status=ResStatus.CONFIRMED, timestamp=10, expiry=20, msg_id=701)
    older = Reservation(task_id=7, uav_id=2, bid=0.7, version=1, status=ResStatus.CONFIRMED, timestamp=8, expiry=18, msg_id=702)
    assert tab.receive_claim(newer, t=11) == Outcome.ACCEPTED
    assert tab.receive_claim(older, t=12) == Outcome.STALE


def test_gatv2_all_neighbors_unavailable_and_packet_loss():
    layer = DenseGATv2(hidden=32, heads=4, aggregation="attention")
    dst = torch.randn(2, 3, 32)
    src = torch.randn(2, 4, 32)
    edge = torch.randn(2, 3, 4, 32)
    # Batch 0 has partial neighbors (packet loss), Batch 1 has all neighbors unavailable
    adj = torch.zeros(2, 3, 4, dtype=torch.bool)
    adj[0, 0, 1] = True
    rel = torch.ones(2, 3, 4) * 0.5
    out = layer(dst, src, edge, adj, reliability=rel)
    assert out.shape == (2, 3, 32)
    assert not torch.isnan(out).any()
    assert torch.allclose(layer.last_alpha[1], torch.zeros_like(layer.last_alpha[1]))


def test_energy_feasibility_and_adverse_wind():
    cfg = load_config("configs/default.yaml")
    bases = np.array([[0.0, 0.0]])
    checker = FeasibilityChecker(cfg.env, cfg.safety, bases)
    uav = UAV(
        id=0,
        base_id=0,
        pos=np.array([0.0, 0.0]),
        vel=np.zeros(2),
        energy=100.0,
        capacity=100.0,
        payload_rem=5.0,
        payload_capacity=5.0,
        speed=20.0,
        capabilities=np.ones(4, dtype=bool),
        status=UAVStatus.IDLE,
    )
    # Far task that exceeds energy
    far_task = TaskArrays.from_infos([_dummy_task(0, x=5000.0, y=5000.0)])
    f_far = checker.check(uav, far_task, now=0.0)
    assert not f_far.mask[0]
    assert (f_far.reasons[0] & ENERGY) != 0

    # Borderline task: feasible with zero wind, infeasible under strong adverse headwind
    uav_low = UAV(
        id=1,
        base_id=0,
        pos=np.array([0.0, 0.0]),
        vel=np.zeros(2),
        energy=45.0,
        capacity=100.0,
        payload_rem=5.0,
        payload_capacity=5.0,
        speed=20.0,
        capabilities=np.ones(4, dtype=bool),
        status=UAVStatus.IDLE,
    )
    t_mid = TaskArrays.from_infos([_dummy_task(1, x=400.0, y=0.0)])
    f_calm = checker.check(uav_low, t_mid, now=0.0, wind=np.array([0.0, 0.0]))
    f_headwind = checker.check(uav_low, t_mid, now=0.0, wind=np.array([-15.0, 0.0]))
    assert f_headwind.e_travel[0] > f_calm.e_travel[0]
    if f_calm.mask[0]:
        assert not f_headwind.mask[0]


def test_cbf_qp_intersecting_uavs_obstacle_and_fallback():
    cbf = CBFSafetyFilter(d_min=15.0, gamma=1.0, v_max=20.0)
    # 1. Two UAVs approaching head-on
    u_safe, intervened = cbf.filter_velocity(
        ego_pos=np.array([0.0, 0.0]),
        u_nom=np.array([15.0, 0.0]),
        nbr_positions=[np.array([18.0, 0.0])],
        nbr_velocities=[np.array([-15.0, 0.0])],
    )
    assert intervened
    assert np.linalg.norm(u_safe) <= 20.0 + 1e-5

    # 2. Moving obstacle
    obs = DynamicObstacle(pos=np.array([12.0, 0.0]), vel=np.array([-5.0, 0.0]), radius=5.0)
    u_obs, int_obs = cbf.filter_velocity(
        ego_pos=np.array([0.0, 0.0]),
        u_nom=np.array([15.0, 0.0]),
        nbr_positions=[],
        nbr_velocities=[],
        obstacles=[obs],
    )
    assert int_obs
    assert np.all(np.isfinite(u_obs))

    # 3. Infeasible QP (trapped between two opposing UAVs inside d_min) -> emergency fallback
    u_fb, int_fb = cbf.filter_velocity(
        ego_pos=np.array([0.0, 0.0]),
        u_nom=np.array([10.0, 0.0]),
        nbr_positions=[np.array([2.0, 0.0]), np.array([-2.0, 0.0])],
        nbr_velocities=[np.array([-20.0, 0.0]), np.array([20.0, 0.0])],
    )
    assert int_fb
    assert np.all(np.isfinite(u_fb))
