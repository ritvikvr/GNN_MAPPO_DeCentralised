"""Consensus-Based Bundle Algorithm (CBBA), ACBBA, and Qian & Fu One-Shot Lease.

Includes:
- Decentralized implementations (`DecentralizedCBBA`, `DecentralizedACBBA`,
  `DecentralizedQianFuLease`) that communicate exclusively via `CommNetwork`
  using per-UAV local tables (no oracle access to other UAVs' state).
- Centralized upper-bound oracle baselines (`CBBA_Oracle`, `CBBA_ETC_Oracle`,
  `ACBBA_Oracle`, `QianFuOneShotLease_Oracle`) preserved for backward compatibility.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import numpy as np

from ..environment.uav import Action, ActionKind, UAVStatus
from .common import build_candidates


class CBBA_Oracle:
    """Centralized upper-bound oracle CBBA (reads global env state)."""
    name = "cbba_oracle"
    centralized = True

    def __init__(self, etc: bool = False, etc_threshold: float = 0.05, max_bundle_size: int = 3):
        self.etc = etc
        self.etc_threshold = etc_threshold
        self.max_bundle_size = max_bundle_size
        self.last_sent_bids: Dict[int, np.ndarray] = {}

    def act(self, env) -> Dict[int, Action]:
        c = build_candidates(env)
        if not c.uav_ids or not c.task_ids:
            return {}

        nt = len(c.task_ids)
        y = np.zeros(nt)
        z = -np.ones(nt, dtype=int)
        scores = np.where(c.feasible, c.utility, -np.inf)

        bundles: Dict[int, List[int]] = {uid: [] for uid in c.uav_ids}
        for i, uid in enumerate(c.uav_ids):
            u_scores = scores[i].copy()
            while len(bundles[uid]) < self.max_bundle_size and np.isfinite(u_scores).any():
                best_task_idx = int(np.argmax(u_scores))
                if u_scores[best_task_idx] <= 0:
                    break
                bid_val = u_scores[best_task_idx]
                tid = c.task_ids[best_task_idx]
                if bid_val > y[best_task_idx]:
                    y[best_task_idx] = bid_val
                    z[best_task_idx] = uid
                    bundles[uid].append(tid)
                u_scores[best_task_idx] = -np.inf

        assignments: List[tuple[int, int]] = []
        for tid_idx, tid in enumerate(c.task_ids):
            winner = z[tid_idx]
            if winner >= 0:
                assignments.append((winner, tid))

        actions: Dict[int, Action] = {}
        claimed = set()
        for uid, tid in assignments:
            if uid not in actions and tid not in claimed:
                actions[uid] = Action(ActionKind.TASK, task_id=tid)
                claimed.add(tid)
        return actions


class CBBA_ETC_Oracle(CBBA_Oracle):
    name = "cbba_etc_oracle"

    def __init__(self, max_bundle_size: int = 3):
        super().__init__(etc=True, etc_threshold=0.08, max_bundle_size=max_bundle_size)


class ACBBA_Oracle(CBBA_Oracle):
    name = "acbba_oracle"

    def __init__(self, max_bundle_size: int = 3):
        super().__init__(etc=True, etc_threshold=0.15, max_bundle_size=max_bundle_size)


class QianFuOneShotLease_Oracle(CBBA_Oracle):
    name = "qian_fu_oneshot_oracle"

    def __init__(self):
        super().__init__(etc=False, max_bundle_size=1)


# Backward-compatible aliases
CBBA = CBBA_Oracle
CBBA_ETC = CBBA_ETC_Oracle
ACBBA = ACBBA_Oracle
QianFuOneShotLease = QianFuOneShotLease_Oracle


class DecentralizedCBBA:
    """Decentralized CBBA: per-UAV bundle, winning-bid y, winner z, timestamps s,
    exchanged exclusively via `env.comm` (CommNetwork)."""
    name = "decentralized_cbba"
    centralized = False

    def __init__(self, max_bundle_size: int = 3, async_rebroadcast: bool = False):
        self.max_bundle_size = max_bundle_size
        self.async_rebroadcast = async_rebroadcast
        self.y: Dict[int, Dict[int, float]] = {}
        self.z: Dict[int, Dict[int, int]] = {}
        self.s: Dict[int, Dict[int, int]] = {}
        self.bundles: Dict[int, List[int]] = {}
        self.inbox_cache: Dict[int, List[dict]] = {}

    def _local_bid(self, u, task) -> float:
        dist = float(np.linalg.norm(u.pos - task.pos))
        eta = dist / max(float(u.speed), 1e-6)
        return float(task.weight) / (1.0 + 0.05 * eta)

    def act(self, env) -> Dict[int, Action]:
        t = int(getattr(env, "t", 0))
        comm = getattr(env, "comm", None)
        known_tasks = {tk.id: tk for tk in getattr(env, "tasks", []) if getattr(tk, "status", None) is not None}

        # 1. Process received messages from CommNetwork
        if comm is not None and hasattr(comm, "receive"):
            for u in env.uavs:
                if u.status == UAVStatus.FAILED:
                    continue
                msgs = comm.receive(u.id, t)
                uy = self.y.setdefault(u.id, {})
                uz = self.z.setdefault(u.id, {})
                us = self.s.setdefault(u.id, {})
                for msg in msgs:
                    sender = msg.get("sender")
                    if sender is None:
                        continue
                    us[sender] = max(us.get(sender, -1), int(msg.get("t", t)))
                    for tid, (bid_v, win_id) in msg.get("table", {}).items():
                        cur_b = uy.get(tid, 0.0)
                        cur_w = uz.get(tid, -1)
                        if bid_v > cur_b or (bid_v == cur_b and win_id >= 0 and (cur_w < 0 or win_id < cur_w)):
                            uy[tid] = float(bid_v)
                            uz[tid] = int(win_id)

        # 2. Bundle construction per UAV using only local tables
        actions: Dict[int, Action] = {}
        for u in env.uavs:
            if u.status == UAVStatus.FAILED:
                continue
            uy = self.y.setdefault(u.id, {})
            uz = self.z.setdefault(u.id, {})
            ub = self.bundles.setdefault(u.id, [])
            ub[:] = [tid for tid in ub if uz.get(tid) == u.id]

            while len(ub) < self.max_bundle_size:
                best_tid = None
                best_bid = 0.0
                for tid, tk in known_tasks.items():
                    if tid in ub:
                        continue
                    b = self._local_bid(u, tk)
                    if b > uy.get(tid, 0.0) and b > best_bid:
                        best_bid = b
                        best_tid = tid
                if best_tid is None:
                    break
                uy[best_tid] = best_bid
                uz[best_tid] = u.id
                ub.append(best_tid)

            # 3. Broadcast local table via CommNetwork
            if comm is not None and hasattr(comm, "broadcast"):
                table_payload = {tid: (uy[tid], uz[tid]) for tid in uy}
                if table_payload or self.async_rebroadcast:
                    comm.broadcast(u.id, t, {"sender": u.id, "t": t, "table": table_payload})

            if ub:
                actions[u.id] = Action(ActionKind.TASK, task_id=ub[0])
        return actions


class DecentralizedACBBA(DecentralizedCBBA):
    """Asynchronous CBBA with event-driven rebroadcast on delayed/lossy views."""
    name = "decentralized_acbba"

    def __init__(self, max_bundle_size: int = 3):
        super().__init__(max_bundle_size=max_bundle_size, async_rebroadcast=True)


class DecentralizedQianFuLease(DecentralizedCBBA):
    """Qian & Fu-style one-shot lease: single-task proposal, no renewal,
    unacknowledged offers expire after `lease_window` steps."""
    name = "decentralized_qian_fu_lease"

    def __init__(self, lease_window: int = 24):
        super().__init__(max_bundle_size=1, async_rebroadcast=False)
        self.lease_window = lease_window
        self.lease_expiry: Dict[int, Tuple[int, int]] = {}

    def act(self, env) -> Dict[int, Action]:
        t = int(getattr(env, "t", 0))
        for uid, (tid, exp) in list(self.lease_expiry.items()):
            if t >= exp:
                self.lease_expiry.pop(uid, None)
                if uid in self.bundles:
                    self.bundles[uid] = []
        actions = super().act(env)
        for uid, act in actions.items():
            if uid not in self.lease_expiry and act.task_id is not None:
                self.lease_expiry[uid] = (act.task_id, t + self.lease_window)
        return actions
