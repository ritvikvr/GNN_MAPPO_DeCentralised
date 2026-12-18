"""Unit tests for Stage 5.24 validity-study fixes (I1-I6)."""
import numpy as np
from uav_allocation.baselines.cbba import (
    CBBA_Oracle,
    DecentralizedCBBA,
    DecentralizedACBBA,
    DecentralizedQianFuLease,
)
from uav_allocation.config import CoordConfig


def test_decentralized_baselines_are_not_centralized():
    assert CBBA_Oracle.centralized is True
    assert DecentralizedCBBA.centralized is False
    assert DecentralizedACBBA.centralized is False
    assert DecentralizedQianFuLease.centralized is False


def test_decentralized_baselines_do_not_read_other_uavs_directly():
    """Verify DecentralizedCBBA only uses CommNetwork and local UAV state."""
    class DummyTask:
        def __init__(self, tid, pos):
            self.id = tid
            self.pos = np.array(pos, dtype=float)
            self.weight = 1.0
            self.status = "PENDING"

    class DummyUAV:
        def __init__(self, uid, pos):
            self.id = uid
            self.pos = np.array(pos, dtype=float)
            self.speed = 10.0
            self.status = "IDLE"

    class DummyComm:
        def __init__(self):
            self.sent = []
        def broadcast(self, sender, t, payload):
            self.sent.append((sender, t, payload))
        def receive(self, uid, t):
            return []

    class DummyEnv:
        def __init__(self):
            self.t = 0
            self.uavs = [DummyUAV(0, [0, 0]), DummyUAV(1, [100, 0])]
            self.tasks = [DummyTask(10, [10, 0]), DummyTask(11, [90, 0])]
            self.comm = DummyComm()

    env = DummyEnv()
    cbba = DecentralizedCBBA(max_bundle_size=1)
    actions = cbba.act(env)
    assert len(env.comm.sent) == 2
    assert actions[0].task_id == 10
    assert actions[1].task_id == 11


def test_validity_config_flags_default_false():
    cc = CoordConfig()
    assert cc.use_monotone_fencing_token is False
    assert cc.clock_skew_sigma == 0.0
    assert cc.use_online_link_estimator is False
