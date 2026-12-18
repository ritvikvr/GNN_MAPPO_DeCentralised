"""Glue between per-UAV reservation tables and the lossy network: the decentralized reservation protocol.

Message kinds used: ANNOUNCE (ground -> UAV, task descriptor), HEARTBEAT (state + gossip of live claims, completed
task ids and recently learned task descriptors), REQUEST (new/confirmed/renewed claim, immediate), RELEASE.
No UAV ever reads another UAV's table: all information crosses the network as `Message`s.
"""
from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import replace
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from ..config import CommConfig, CoordConfig
from ..environment.communication import CommNetwork, Message, MsgKind
from ..environment.task import TaskInfo
from .reservations import (
    LocalReservationTable,
    NeighborInfo,
    Outcome,
    Reservation,
    ResStatus,
    compute_adaptive_lease,
    compute_mobility_cost,
    confidence_weighted_utility,
)

Event = Tuple[int, str, int]   # (uav_id, name, task_id)


class CoordinationLayer:
    def __init__(self, n_uavs: int, cc: CoordConfig, mc: CommConfig, comm: CommNetwork):
        self.n, self.cc, self.mc, self.comm = n_uavs, cc, mc, comm
        self.tables = [LocalReservationTable(i, cc.lease_duration, cc.confirm_window, cc.renew_period)
                       for i in range(n_uavs)]
        self.adj = np.zeros((n_uavs, n_uavs), dtype=bool)
        self.protocol_intents = [0] * n_uavs  # ProtocolIntent per UAV
        self.comm_gates = [0] * n_uavs        # CommAction per UAV (0=TRANSMIT, 1=SUPPRESS)
        self.metrics: Dict[str, Any] = defaultdict(float)
        self.metrics["reservation_latencies"] = []
        self.metrics["conflict_log"] = []          # (step, task_id, loser, winner)
        self.metrics["suppressed_heartbeats"] = 0
        self.metrics["sent_heartbeats"] = 0
        self.metrics["discovery_latencies"] = []    # t_detected - t_created
        self._ids = itertools.count(1_000_000)    # claim msg ids (distinct from network ids)
        self._prev_nbrs: List[set[int]] = [set() for _ in range(n_uavs)]
        self._last_heard: List[Dict[int, int]] = [{} for _ in range(n_uavs)]

    # ------------------------------------------------------------------ topology
    def begin_step(self, t: int, pos: np.ndarray, alive: np.ndarray) -> None:
        self.adj = self.comm.adjacency(pos, t, alive)
        # Heartbeat-timeout failure detection (replaces alive oracle):
        # A peer is inferred failed if previously heard from and silent beyond neighbor_timeout.
        if self.cc.failure_aware_release:
            timeout = int(self.mc.neighbor_timeout)
            for uid, tab in enumerate(self.tables):
                tab.confirmed_failed_uavs = {
                    peer for peer, last_t in self._last_heard[uid].items()
                    if t - last_t > timeout
                }
        # Decentralized neighbour-reappearance reconciliation (no global partition oracle):
        # When a UAV observes a newly reachable neighbour, it exchanges its live claims.
        if self.cc.enabled:
            for uid in range(self.n):
                if not alive[uid]:
                    self._prev_nbrs[uid] = set()
                    continue
                cur_nbrs = set(int(x) for x in self._nbrs(uid))
                reappeared = cur_nbrs - self._prev_nbrs[uid]
                if reappeared:
                    tab = self.tables[uid]
                    for claim in tab.live_claims():
                        self._send_claim(uid, claim, tab.tasks.get(claim.task_id), t, to=list(reappeared))
                    self.metrics["partition_merges"] += 1
                self._prev_nbrs[uid] = cur_nbrs

    def set_protocol_intent(self, uid: int, intent: int) -> None:
        self.protocol_intents[uid] = int(intent)

    def set_comm_gate(self, uid: int, comm_action: int) -> None:
        self.comm_gates[uid] = int(comm_action)

    def renew_lease(self, uid: int, t: int) -> None:
        tab = self.tables[uid]
        if tab.own is not None:
            r = tab.set_executing(t, next(self._ids)) if tab.own.status == ResStatus.EXECUTING else replace(
                tab.own, timestamp=t, expiry=t + tab.lease, msg_id=next(self._ids)
            )
            tab.own = r
            tab.claims[r.task_id] = r
            tab._last_renew = t
            self._send_claim(uid, r, tab.tasks.get(r.task_id), t)
            self.metrics["renews"] += 1

    def _nbrs(self, uid: int) -> np.ndarray:
        return np.nonzero(self.adj[uid])[0]

    # ------------------------------------------------------------------ announcements
    def announce(self, info: TaskInfo, t: int) -> None:
        for i in range(self.n):
            self.comm.ground_send(Message(MsgKind.ANNOUNCE, -1, {"task": info}, 48, t), i, t, self.mc.command_loss)

    # ------------------------------------------------------------------ own claims
    def request(
        self,
        uid: int,
        info: TaskInfo,
        bid: float,
        t: int,
        confirm_window: int = 0,
        remaining_eta: float | None = None,
        estimated_energy_cost: float | None = None,
        capacity: float | None = None,
    ) -> Reservation:
        tab = self.tables[uid]
        tab.learn_task(info, t)
        if not self.cc.enabled:
            return tab.commit_local(info.id, bid, t, next(self._ids))
        eff_bid = (
            confidence_weighted_utility(
                bid=float(bid),
                confidence=float(np.clip(bid, 0.0, 1.0)),
                energy_margin=0.5,
                eta=10.0,
                comm_risk=float(self.mc.loss_prob),
            )
            if self.cc.confidence_weighted
            else float(bid)
        )
        r = tab.request(info.id, eff_bid, t, next(self._ids), confirm_window=confirm_window)
        if self.cc.adaptive_lease:
            l_min_eff = self.cc.lease_min
            if self.cc.reliability_adaptive_e7 and float(self.mc.loss_prob) > 0.15:
                l_min_eff = min(self.cc.lease_max, max(self.cc.lease_min, int(np.ceil(2 * int(self.mc.delay_max) + 2))))
            eff_lease = compute_adaptive_lease(
                progress=0.0,
                comm_uncertainty=float(self.mc.loss_prob),
                l_min=l_min_eff,
                l_max=self.cc.lease_max,
            )
            r = replace(r, expiry=t + eff_lease)
            tab.own = r
            tab.claims[info.id] = r
        if self.cc.mobility_aware_e9 and remaining_eta is not None and estimated_energy_cost is not None and capacity is not None:
            j_val = compute_mobility_cost(
                remaining_eta=float(remaining_eta),
                estimated_energy_cost=float(estimated_energy_cost),
                deadline=float(info.deadline),
                evaluation_step=t,
                capacity=float(capacity),
            )
            r = replace(
                r,
                j_stamped=j_val,
                remaining_eta=float(remaining_eta),
                estimated_energy_cost=float(estimated_energy_cost),
                evaluation_step=t,
            )
            tab.own = r
            tab.claims[info.id] = r
        self.metrics["requests"] += 1
        self._send_claim(uid, r, info, t)
        return r

    def _send_claim(self, uid: int, r: Reservation, info: TaskInfo | None, t: int, to: Sequence[int] | None = None) -> None:
        kind = MsgKind.REQUEST
        proto_intent = self.protocol_intents[uid] if uid < len(self.protocol_intents) else 0
        r_stamped = replace(r, protocol_intent=int(proto_intent))
        msg = Message(kind, uid, {"res": r_stamped, "task": info}, self.mc.claim_bytes + 40, t)
        self.comm.broadcast(msg, self._nbrs(uid) if to is None else to, t)

    def release(self, uid: int, t: int, completed: bool) -> None:
        tab = self.tables[uid]
        rec = tab.release_own(t, completed, next(self._ids))
        if rec is None:
            return
        self.metrics["releases"] += 1
        if not self.cc.enabled:
            return
        msg = Message(MsgKind.RELEASE, uid, {"res": rec, "completed": completed}, self.mc.claim_bytes, t)
        self.comm.broadcast(msg, self._nbrs(uid), t)

    def set_executing(self, uid: int, t: int) -> None:
        tab = self.tables[uid]
        r = tab.set_executing(t, next(self._ids))
        if r is not None and self.cc.enabled:
            self._send_claim(uid, r, tab.tasks.get(r.task_id), t)

    # ------------------------------------------------------------------ periodic work
    def tick(self, t: int, link_since: np.ndarray, alive: np.ndarray) -> List[Event]:
        events: List[Event] = []
        for i, tab in enumerate(self.tables):
            if not alive[i]:
                continue
            tab.prune(t)
            tab.drop_stale_neighbors(t, self.mc.neighbor_timeout)
            if not self.cc.enabled:
                continue
            # Dynamic consistency window: ensure confirmation window covers channel RTT under packet delay
            min_window = 2 * int(self.mc.delay_max) + 1 if hasattr(self.mc, "delay_max") and self.mc.delay_max > 0 else None
            recs, evs = tab.tick(t, int(link_since[i]), self._ids, min_confirm_window=min_window)
            fresh = {tid for name, tid in evs if name == "confirmed"}
            for r in recs:
                if r.task_id in fresh and r.status == ResStatus.CONFIRMED:
                    self.metrics["confirmed"] += 1
                    self.metrics["reservation_latencies"].append(t - r.t_request)
                self._send_claim(i, r, tab.tasks.get(r.task_id), t)
            for name, tid in evs:
                if name == "lease_expired":
                    self.metrics["lease_expired"] += 1
                events.append((i, name, tid))
        return events

    def send_heartbeats(self, t: int, uavs: Sequence[Any]) -> None:
        if not self.cc.enabled and self.mc.heartbeat_period <= 0:
            return
        for u in uavs:
            if not u.comm_ok(t):
                continue
            # Communication send-gate: if suppressed and no critical active claim or state change, save bandwidth
            tab = self.tables[u.id]
            is_suppressed = bool(self.comm_gates[u.id] == 1) if u.id < len(self.comm_gates) else False
            if self.cc.heartbeat_urgency_confirmed:
                has_urgent_claim = tab.own is not None and tab.own.status in (ResStatus.PROVISIONAL, ResStatus.CONFIRMED)
            else:
                has_urgent_claim = tab.own is not None and tab.own.status == ResStatus.PROVISIONAL

            if is_suppressed and not has_urgent_claim:
                self.metrics["suppressed_heartbeats"] += 1
                continue
            self.metrics["sent_heartbeats"] += 1

            claims = tab.live_claims() if self.cc.enabled else []
            recent = [tab.tasks[k] for k, ts in tab.known_since.items() if k in tab.tasks and t - ts <= 10][:8]
            done = [k for k, ts in tab.done.items() if t - ts <= 40][:32]
            state = dict(pos=u.pos.copy(), vel=u.vel.copy(), energy=u.energy, capacity=u.capacity,
                         payload_rem=u.payload_rem, payload_capacity=u.payload_capacity, speed=u.speed,
                         capabilities=u.capabilities, status=int(u.status), task_id=tab.own.task_id if tab.own else -1)
            size = self.mc.heartbeat_bytes + self.mc.claim_bytes * len(claims) + 8 * len(done) + 40 * len(recent)
            msg = Message(MsgKind.HEARTBEAT, u.id, dict(state=state, claims=claims, done=done, tasks=recent), size, t)
            self.comm.broadcast(msg, self._nbrs(u.id), t)

    # ------------------------------------------------------------------ delivery
    def deliver(self, t: int, alive: np.ndarray) -> List[Event]:
        events: List[Event] = []
        for r, msg in self.comm.deliver(t):
            if not alive[r]:
                continue
            tab = self.tables[r]
            p = msg.payload
            if msg.kind == MsgKind.ANNOUNCE:
                tab.learn_task(p["task"], t)
            elif msg.kind == MsgKind.HEARTBEAT:
                self._last_heard[r][msg.sender] = t
                s = p["state"]
                tab.neighbors[msg.sender] = NeighborInfo(
                    msg.sender, s["pos"], s["vel"], s["energy"], s["capacity"], s["payload_rem"],
                    s["payload_capacity"], s["speed"], s["capabilities"], s["status"], s["task_id"],
                    msg.send_time, t)
                for info in p["tasks"]:
                    tab.learn_task(info, t)
                for tid in p["done"]:
                    if tid not in tab.done:
                        tab.mark_done(tid, t)
                if self.cc.enabled:
                    for res in p["claims"]:
                        self._claim(r, res, t, events)
            elif self.cc.enabled and msg.kind in (MsgKind.REQUEST, MsgKind.RELEASE):
                if p.get("task") is not None:
                    tab.learn_task(p["task"], t)
                self._claim(r, p["res"], t, events)
                if msg.kind == MsgKind.RELEASE and p.get("completed"):
                    tab.mark_done(p["res"].task_id, t)
            elif msg.kind == MsgKind.COMMAND:
                if not hasattr(self, "_baseline_inbox"):
                    self._baseline_inbox: Dict[int, List[Message]] = {}
                self._baseline_inbox.setdefault(r, []).append(msg)
        return events

    def pop_baseline_inbox(self, uid: int) -> List[Message]:
        if not hasattr(self, "_baseline_inbox"):
            return []
        return self._baseline_inbox.pop(uid, [])

    def _claim(self, r: int, res: Reservation, t: int, events: List[Event]) -> None:
        tab = self.tables[r]
        mine_before = tab.own
        if self.cc.challenge_enabled:
            ex = tab.claims.get(res.task_id)
            if ex is not None and ex.uav_id != res.uav_id and ex.status == ResStatus.CONFIRMED:
                hyst_eff = (
                    self.cc.challenge_hysteresis * (1.0 + 2.0 * float(self.mc.loss_prob))
                    if (self.cc.reliability_adaptive_e7 and float(self.mc.loss_prob) > 0.15)
                    else self.cc.challenge_hysteresis
                )
                if tab.challenge_claim(
                    res.task_id,
                    float(res.bid),
                    t,
                    hysteresis=hyst_eff,
                    stability_window=self.cc.stability_window,
                ):
                    self.metrics["challenges"] += 1
        proto_intent = self.protocol_intents[r] if r < len(self.protocol_intents) else 0
        out = tab.receive_claim(res, t, protocol_intent=proto_intent, use_mobility_key=self.cc.mobility_aware_e9)
        if out == Outcome.STALE:
            self.metrics["stale_rejected"] += 1
        elif out == Outcome.LOST_OWN:
            self.metrics["conflicts"] += 1
            self.metrics["yields"] += 1
            self.metrics["discovery_latencies"].append(t - res.timestamp)
            events.append((r, "yield", res.task_id))
            if mine_before is not None:
                self.metrics["conflict_log"].append((t, res.task_id, r, res.uav_id))
        elif out == Outcome.KEPT and tab.own is not None and tab.own.task_id == res.task_id:
            self.metrics["conflicts"] += 1
            self.metrics["discovery_latencies"].append(t - res.timestamp)
            # defend: tell the rival we outrank it, right now (don't wait for the next heartbeat)
            self._send_claim(r, tab.own, tab.tasks.get(res.task_id), t, to=[res.uav_id])
            self.metrics["defends"] += 1
