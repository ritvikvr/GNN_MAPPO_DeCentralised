"""Unit and integration tests for E9 versioned mobility-aware reservation arbitration."""
import math
import pytest

from uav_allocation.coordination.conflict_resolution import mobility_winner
from uav_allocation.coordination.reservations import (
    LocalReservationTable,
    Outcome,
    Reservation,
    ResStatus,
    compute_mobility_cost,
)


def test_lower_mobility_cost_wins_and_equal_cost_tiebreaks():
    r_fast = Reservation(1, 2, 0.5, 0, ResStatus.CONFIRMED, 1, 20, msg_id=1, j_stamped=0.2)
    r_slow = Reservation(1, 1, 0.5, 0, ResStatus.CONFIRMED, 1, 20, msg_id=2, j_stamped=0.8)
    assert mobility_winner(r_fast, r_slow) is r_fast
    assert mobility_winner(r_slow, r_fast) is r_fast

    # Equal cost & bid -> lower uav_id wins
    r_u1 = Reservation(1, 1, 0.5, 0, ResStatus.CONFIRMED, 1, 20, msg_id=3, j_stamped=0.4)
    r_u2 = Reservation(1, 2, 0.5, 0, ResStatus.CONFIRMED, 1, 20, msg_id=4, j_stamped=0.4)
    assert mobility_winner(r_u1, r_u2) is r_u1


def test_immutable_snapshot_and_nan_rejection():
    j = compute_mobility_cost(remaining_eta=10.0, estimated_energy_cost=5.0, deadline=50.0, evaluation_step=0, capacity=100.0)
    assert 0.0 <= j <= 1.0
    with pytest.raises(ValueError):
        compute_mobility_cost(float("nan"), 5.0, 50.0, 0, 100.0)
    with pytest.raises(ValueError):
        compute_mobility_cost(10.0, float("inf"), 50.0, 0, 100.0)


def test_executing_protection_and_tombstones():
    tab = LocalReservationTable(0, 12, 3, 4)
    exec_r = Reservation(1, 1, 0.3, 0, ResStatus.EXECUTING, 2, 20, msg_id=10, j_stamped=0.9)
    newer_prov = Reservation(1, 2, 0.9, 1, ResStatus.PROVISIONAL, 5, 25, msg_id=11, j_stamped=0.1)
    assert tab.receive_claim(exec_r, t=3, use_mobility_key=True) == Outcome.ACCEPTED
    # Even though newer_prov has version=1 and lower j_stamped, EXECUTING owner is protected
    assert tab.receive_claim(newer_prov, t=6, use_mobility_key=True) == Outcome.KEPT

    # Completed tombstone cannot be resurrected by stale EXECUTING
    tab.mark_done(2, t=7)
    stale_exec = Reservation(2, 1, 0.9, 0, ResStatus.EXECUTING, 2, 20, msg_id=12, j_stamped=0.1)
    assert tab.receive_claim(stale_exec, t=8, use_mobility_key=True) == Outcome.DONE


def test_older_sequence_rejected_and_order_independent_reconcile():
    r_new = Reservation(3, 1, 0.6, 0, ResStatus.CONFIRMED, 4, 20, msg_id=20, sequence_number=2, j_stamped=0.3)
    r_old = Reservation(3, 1, 0.6, 0, ResStatus.CONFIRMED, 2, 18, msg_id=21, sequence_number=1, j_stamped=0.1)
    tab = LocalReservationTable(9, 12, 3, 4)
    assert tab.receive_claim(r_new, t=5, use_mobility_key=True) == Outcome.ACCEPTED
    assert tab.receive_claim(r_old, t=6, use_mobility_key=True) == Outcome.STALE
    assert tab.receive_claim(r_new, t=7, use_mobility_key=True) == Outcome.DUPLICATE


def test_e9_changes_winner_vs_e7_and_rejects_negative_inputs():
    # E7 (bid-only) picks UAV 1 (bid 0.8 > 0.6); E9 picks UAV 2 (j_stamped 0.1 < 0.9)
    r_u1 = Reservation(1, 1, 0.8, 0, ResStatus.CONFIRMED, 1, 20, msg_id=30, j_stamped=0.9)
    r_u2 = Reservation(1, 2, 0.6, 0, ResStatus.CONFIRMED, 1, 20, msg_id=31, j_stamped=0.1)

    t_e7 = LocalReservationTable(9, 12, 3, 4)
    t_e7.merge_claims([r_u1, r_u2], t=2)
    assert t_e7.claims[1].uav_id == 1

    t_e9 = LocalReservationTable(9, 12, 3, 4)
    t_e9.receive_claim(r_u1, t=2, use_mobility_key=True)
    t_e9.receive_claim(r_u2, t=2, use_mobility_key=True)
    assert t_e9.claims[1].uav_id == 2

    with pytest.raises(ValueError):
        compute_mobility_cost(-1.0, 5.0, 50.0, 0, 100.0)
    with pytest.raises(ValueError):
        compute_mobility_cost(10.0, 5.0, 50.0, 0, 0.0)


def test_stale_executing_after_released_and_receiver_time_invariance():
    tab = LocalReservationTable(9, 12, 3, 4)
    rel = Reservation(4, 1, 0.8, 0, ResStatus.RELEASED, 5, 20, msg_id=40)
    stale_exec = Reservation(4, 1, 0.8, 0, ResStatus.EXECUTING, 3, 20, msg_id=41, j_stamped=0.1)
    assert tab.receive_claim(rel, t=6, use_mobility_key=True) == Outcome.RELEASED
    assert tab.receive_claim(stale_exec, t=7, use_mobility_key=True) == Outcome.STALE

    # Receiver-time invariance: same winner at t=2 and t=15
    a = Reservation(5, 1, 0.6, 0, ResStatus.CONFIRMED, 1, 30, msg_id=50, j_stamped=0.7)
    b = Reservation(5, 2, 0.6, 0, ResStatus.CONFIRMED, 1, 30, msg_id=51, j_stamped=0.2)
    t_early = LocalReservationTable(9, 12, 3, 4)
    t_late = LocalReservationTable(9, 12, 3, 4)
    t_early.receive_claim(a, t=2, use_mobility_key=True)
    t_early.receive_claim(b, t=2, use_mobility_key=True)
    t_late.receive_claim(a, t=15, use_mobility_key=True)
    t_late.receive_claim(b, t=15, use_mobility_key=True)
    assert t_early.claims[5].uav_id == t_late.claims[5].uav_id == 2


def test_actual_mobility_inputs_from_feasibility_checker():
    import numpy as np
    from uav_allocation.config import load_config, with_changes
    from uav_allocation.coordination.protocol import CoordinationLayer
    from uav_allocation.environment.communication import CommNetwork
    from uav_allocation.environment.task import TaskInfo
    from uav_allocation.environment.uav import UAV, UAVStatus
    from uav_allocation.safety.feasibility import FeasibilityChecker, TaskArrays

    cfg = with_changes(load_config("configs/default.yaml"), {"coordination": {"mobility_aware_e9": True}})
    checker = FeasibilityChecker(cfg.env, cfg.safety, np.array([[0.0, 0.0]]))
    tinfo = TaskInfo(0, 100.0, 0.0, 0, 1.0, 5.0, 200.0, 1.0, 0)
    ta = TaskArrays.from_infos([tinfo])

    u_near = UAV(id=0, base_id=0, pos=np.array([80.0, 0.0]), vel=np.zeros(2), energy=100.0, capacity=100.0, payload_rem=5.0, payload_capacity=5.0, speed=20.0, capabilities=np.ones(4, dtype=bool), status=UAVStatus.IDLE)
    u_far = UAV(id=1, base_id=0, pos=np.array([10.0, 0.0]), vel=np.zeros(2), energy=100.0, capacity=100.0, payload_rem=5.0, payload_capacity=5.0, speed=20.0, capabilities=np.ones(4, dtype=bool), status=UAVStatus.IDLE)
    f_near = checker.check(u_near, ta, now=0.0)
    f_far = checker.check(u_far, ta, now=0.0)

    net = CommNetwork(cfg.comm, 2, np.random.default_rng(0))
    cl = CoordinationLayer(2, cfg.coordination, cfg.comm, net)
    r_near = cl.request(0, tinfo, 0.5, t=0, remaining_eta=float(f_near.eta[0]), estimated_energy_cost=float(f_near.e_travel[0]), capacity=u_near.capacity)
    r_far = cl.request(1, tinfo, 0.5, t=0, remaining_eta=float(f_far.eta[0]), estimated_energy_cost=float(f_far.e_travel[0]), capacity=u_far.capacity)
    assert r_near.remaining_eta < r_far.remaining_eta
    assert r_near.j_stamped < r_far.j_stamped
    assert mobility_winner(r_near, r_far) is r_near
