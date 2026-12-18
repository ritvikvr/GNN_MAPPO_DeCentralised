"""Unit and regression tests for Stage 5.24 validity-study fixes."""
import numpy as np
from uav_allocation.baselines.cbba import (
    CBBA_Oracle,
    DecentralizedCBBA,
    DecentralizedACBBA,
    DecentralizedQianFuLease,
)
from uav_allocation.config import Config, CoordConfig
from uav_allocation.evaluation.evaluate import make_policy


def test_decentralized_baselines_are_not_centralized():
    assert CBBA_Oracle.centralized is True
    assert DecentralizedCBBA.centralized is False
    assert DecentralizedACBBA.centralized is False
    assert DecentralizedQianFuLease.centralized is False


def test_decentralized_baselines_reject_unannounced_and_infeasible_tasks():
    """Verify DecentralizedCBBA only considers announced + feasible tasks and uses CommNetwork."""
    class DummyTask:
        def __init__(self, tid, pos, announced=True):
            self.id = tid
            self.pos = np.array(pos, dtype=float)
            self.value = 1.0
            self.announced = announced
            self.status = type("S", (), {"terminal": False})()

    class DummyUAV:
        def __init__(self, uid, pos):
            self.id = uid
            self.pos = np.array(pos, dtype=float)
            self.speed = 10.0
            self.status = "IDLE"

    class DummyComm:
        def __init__(self):
            self.sent = []
        def broadcast(self, msg, receivers, t):
            self.sent.append((msg, receivers, t))
        def deliver(self, t):
            return []

    class DummyFeas:
        def check(self, u, tasks, t):
            # Reject task 12 as infeasible
            return type("F", (), {"feasible": [tk.id != 12 for tk in tasks]})()

    class DummyEnv:
        def __init__(self):
            self.t = 0
            self.uavs = [DummyUAV(0, [0, 0]), DummyUAV(1, [100, 0])]
            self.tasks = [
                DummyTask(10, [10, 0], announced=False),   # unannounced -> must be ignored
                DummyTask(12, [15, 0], announced=True),    # infeasible -> must be rejected
                DummyTask(13, [20, 0], announced=True),    # valid
            ]
            self.comm = DummyComm()
            self.feasibility = DummyFeas()

    env = DummyEnv()
    cbba = DecentralizedCBBA(max_bundle_size=1)
    actions = cbba.act(env)
    assert len(env.comm.sent) == 2
    assert actions[0].task_id == 13
    assert actions[1].task_id == 13


def test_evaluate_registers_decentralized_baselines():
    cfg = Config()
    for name in ["decentralized_cbba", "decentralized_acbba", "decentralized_qian_fu_lease"]:
        pol, _ = make_policy(name, cfg)
        assert pol.centralized is False


def test_validity_config_flags_default_false():
    cc = CoordConfig()
    assert cc.use_monotone_fencing_token is False
    assert cc.clock_skew_sigma == 0.0
    assert cc.use_online_link_estimator is False
    cfg = Config()
    assert cfg.train.curriculum_protocol_start_iter == 0
    assert cfg.reward.yield_penalty == 0.0
    assert hasattr(cfg.train, "bc")


def test_comm_network_single_delivery_delay_and_loss():
    """Verify CommNetwork delay, loss, and single-delivery through CoordinationLayer."""
    from uav_allocation.config import CommConfig
    from uav_allocation.coordination.protocol import CoordinationLayer
    from uav_allocation.environment.communication import CommNetwork, Message, MsgKind

    # 1. Delay=2 means send at t=0 -> delivered at t=1+2=3, not before
    comm = CommNetwork(CommConfig(loss_prob=0.0, delay_min=2, delay_max=2), n_uavs=2, rng=np.random.default_rng(0))
    coord = CoordinationLayer(2, CoordConfig(), CommConfig(), comm)
    msg = Message(kind=MsgKind.COMMAND, sender=0, payload={"table": {1: (0.5, 0)}}, size_bytes=80, send_time=0)
    comm.broadcast(msg, [1], t=0)

    alive = np.array([True, True])
    for step in range(3):
        coord.deliver(step, alive)
        assert coord.pop_baseline_inbox(1) == []
    coord.deliver(3, alive)
    inbox_1 = coord.pop_baseline_inbox(1)
    assert len(inbox_1) == 1
    assert inbox_1[0].payload["table"][1] == (0.5, 0)
    assert coord.pop_baseline_inbox(0) == []

    # 2. Loss=1.0 drops all messages
    comm_loss = CommNetwork(CommConfig(loss_prob=1.0, delay_min=0, delay_max=0), n_uavs=2, rng=np.random.default_rng(0))
    coord_loss = CoordinationLayer(2, CoordConfig(), CommConfig(loss_prob=1.0), comm_loss)
    comm_loss.broadcast(msg, [1], t=0)
    coord_loss.deliver(1, alive)
    assert coord_loss.pop_baseline_inbox(1) == []
