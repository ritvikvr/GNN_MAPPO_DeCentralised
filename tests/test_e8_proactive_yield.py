"""Unit and integration tests for E8 proactive mid-flight conflict resolution."""
from uav_allocation.config import load_config, with_changes
from uav_allocation.coordination.reservations import LocalReservationTable, Outcome, Reservation, ResStatus
from uav_allocation.environment.simulator import UAVTaskEnv
from uav_allocation.environment.uav import UAVStatus


def test_e8_en_route_proactive_yield_does_not_count_as_duplicate_abort():
    cfg = with_changes(load_config("configs/default.yaml"), {
        "env": {"n_uavs": 4, "n_tasks": 4, "n_bases": 1, "arena": 500.0},
        "coordination": {"proactive_yield_e8": True},
    })
    env = UAVTaskEnv(cfg)
    env.reset(seed=2000000)
    u = env.uavs[0]
    u.status = UAVStatus.EN_ROUTE
    u.task_id = 0
    comp = {"duplicate": 0.0}
    env._handle_event(0, "yield", 0, t=5, comp=comp)
    assert u.status == UAVStatus.IDLE
    assert env.m["proactive_yields"] == 1.0
    assert env.m["duplicates"] == 0.0


def test_e8_executing_owner_protected():
    tab = LocalReservationTable(0, 12, 3, 4)
    tab.request(0, 0.4, t=1, msg_id=10)
    tab.set_executing(t=3, msg_id=11)
    rival = Reservation(0, 1, 0.9, 0, ResStatus.CONFIRMED, timestamp=2, expiry=20, msg_id=12)
    assert tab.receive_claim(rival, t=4) == Outcome.KEPT
    assert tab.own is not None and tab.own.status == ResStatus.EXECUTING
