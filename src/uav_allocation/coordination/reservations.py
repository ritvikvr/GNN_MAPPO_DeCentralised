"""Per-UAV lease-based reservation table (the *local view* of the shared task state).

Validity rules (see docs/architecture.md, "Reservation protocol")
----------------------------------------------------------------
A claim ``(task, uav, version, status)`` is:
  * PROVISIONAL after the UAV selects the task. It is *not* exclusive and the UAV does not move.
  * CONFIRMED once, at the owner, (a) ``confirm_window`` steps elapsed since the request, (b) no claim that outranks
    it was received in that window, and (c) the owner's radio was up for the whole window.
    Only a CONFIRMED claim lets the UAV leave for the task.
  * EXECUTING once the UAV arrived and started service (outranks everything).
  * Valid only while its *lease* (``expiry``) is live; owners renew every ``renew_period`` steps. A lease that is not
    renewed (owner failed / partitioned / out of range) simply lapses in the local view, so the task can be re-claimed
    (reassignment after UAV failure). Claims that arrive already expired are rejected as stale.
  * The task ``version`` (epoch) is bumped by an explicit RELEASE / abandon; messages carrying an older version are
    rejected as stale. Contention within one epoch is always settled by the deterministic order, never by arrival order.
Under partitions two UAVs can both CONFIRM the same task; the deterministic order in conflict_resolution.py makes
the loser yield as soon as the two claims meet again (eventual reconciliation, not instant consistency).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import IntEnum
from typing import Dict, List, Optional, Tuple

import numpy as np

from ..environment.task import TaskInfo
from ..environment.uav import UAVStatus


class ResStatus(IntEnum):
    PROVISIONAL = 0
    CONFIRMED = 1
    CHALLENGED = 2
    EXECUTING = 3
    RELEASED = 4
    EXPIRED = 5

    @property
    def live(self) -> bool:
        return self in (ResStatus.PROVISIONAL, ResStatus.CONFIRMED, ResStatus.CHALLENGED, ResStatus.EXECUTING)


@dataclass(frozen=True)
class Reservation:
    task_id: int
    uav_id: int
    bid: float
    version: int          # task epoch this claim targets
    status: ResStatus
    timestamp: int        # step the claim (in this status) was issued
    expiry: int           # lease expiry step
    msg_id: int
    t_request: int = 0    # step the claim was first requested (latency bookkeeping)
    confirm_window: int = 0 # adaptive learned confirmation window (0 = fallback to table default)
    protocol_intent: int = 0 # sender protocol intent (0=AUTO, 1=DEFEND, 2=YIELD, 3=RENEW)
    sequence_number: int = 0 # monotonic per-reservation renewal sequence
    res_uid: str = ""        # persistent reservation identity across renewals
    j_stamped: float = 0.0   # immutable mobility cost stamped at creation/refresh
    remaining_eta: float = 0.0
    estimated_energy_cost: float = 0.0
    evaluation_step: int = 0

    @property
    def reservation_id(self) -> str:
        return self.res_uid if self.res_uid else f"{self.uav_id}:{self.task_id}:{self.version}"

    @property
    def generation(self) -> int:
        return self.version

    @property
    def last_updated_timestamp(self) -> int:
        return self.timestamp


class Outcome(IntEnum):
    ACCEPTED = 0
    RENEWED = 1
    STALE = 2
    DUPLICATE = 3
    KEPT = 4            # a rival claim arrived but our stored (or own) claim outranks it
    REPLACED = 5        # stored remote claim replaced by a higher-ranked remote claim
    LOST_OWN = 6        # our own claim was out-ranked -> caller must yield
    RELEASED = 7
    DONE = 8            # task already known complete / expired


@dataclass
class NeighborInfo:
    uav_id: int
    pos: np.ndarray
    vel: np.ndarray
    energy: float
    capacity: float
    payload_rem: float
    payload_capacity: float
    speed: float
    capabilities: np.ndarray
    status: int
    task_id: int
    sent_time: int
    recv_time: int


@dataclass
class UAVView:
    """Duck-typed UAV snapshot used by the feasibility checker for neighbours."""
    pos: np.ndarray
    energy: float
    capacity: float
    speed: float
    payload_rem: float
    capabilities: np.ndarray
    status: UAVStatus
    id: int = -1


class LocalReservationTable:
    """Everything one UAV knows about tasks, claims and neighbours. No global state."""

    def __init__(self, uav_id: int, lease_duration: int, confirm_window: int, renew_period: int):
        self.uav_id = uav_id
        self.lease, self.confirm_window, self.renew_period = lease_duration, confirm_window, renew_period
        self.tasks: Dict[int, TaskInfo] = {}
        self.claims: Dict[int, Reservation] = {}
        self.epochs: Dict[int, int] = {}
        self.done: Dict[int, int] = {}
        self.own: Optional[Reservation] = None
        self.neighbors: Dict[int, NeighborInfo] = {}
        self._seen: Dict[int, int] = {}
        self._last_renew = 0
        self.known_since: Dict[int, int] = {}
        self.confirmed_failed_uavs: set[int] = set()
        self.yield_cooldown: Dict[int, int] = {}  # tid -> step until which task is quarantined
        self.stale_protection: bool = True
        self.cooldown_steps: int = 8

    # -------------------------------------------------------------- knowledge
    def epoch(self, tid: int) -> int:
        return self.epochs.get(tid, 0)

    def learn_task(self, info: TaskInfo, t: int) -> bool:
        if info.id in self.done or info.id in self.tasks:
            return False
        self.tasks[info.id] = info
        self.known_since[info.id] = t
        return True

    def mark_done(self, tid: int, t: int) -> None:
        self.done[tid] = t
        self.claims.pop(tid, None)
        if self.own is not None and self.own.task_id == tid:
            self.own = None

    def prune(self, t: int) -> None:
        """Drop expired tasks and stale neighbours; bounded memory."""
        for tid in [k for k, v in self.tasks.items() if t >= v.deadline]:
            self.tasks.pop(tid)
            self.done.setdefault(tid, t)
            self.claims.pop(tid, None)
            self.yield_cooldown.pop(tid, None)
        # Clear expired yield cooldowns
        for tid in [k for k, exp in self.yield_cooldown.items() if t >= exp]:
            self.yield_cooldown.pop(tid, None)
        if len(self._seen) > 4096:
            for k in sorted(self._seen)[:2048]:
                self._seen.pop(k)

    def drop_stale_neighbors(self, t: int, timeout: int) -> None:
        for k in [k for k, v in self.neighbors.items() if t - v.recv_time > timeout]:
            self.neighbors.pop(k)

    # -------------------------------------------------------------- own claims
    def request(self, tid: int, bid: float, t: int, msg_id: int, confirm_window: int = 0) -> Reservation:
        r = Reservation(tid, self.uav_id, float(bid), self.epoch(tid), ResStatus.PROVISIONAL, t, t + self.lease,
                        msg_id, t_request=t, confirm_window=int(confirm_window),
                        sequence_number=0, res_uid=f"{self.uav_id}:{tid}:{self.epoch(tid)}")
        self.claims[tid] = r
        self.own = r
        self._last_renew = t
        return r

    def commit_local(self, tid: int, bid: float, t: int, msg_id: int) -> Reservation:
        """Coordination disabled: local, instantly 'confirmed', never broadcast."""
        r = replace(self.request(tid, bid, t, msg_id), status=ResStatus.CONFIRMED)
        self.claims[tid] = r
        self.own = r
        return r

    def release_own(self, t: int, completed: bool, msg_id: int) -> Optional[Reservation]:
        """Release own claim. Returns the RELEASED record to broadcast and bumps the local epoch."""
        if self.own is None:
            return None
        o = self.own
        rec = replace(o, status=ResStatus.RELEASED, timestamp=t, msg_id=msg_id)
        self.claims.pop(o.task_id, None)
        self.epochs[o.task_id] = max(self.epoch(o.task_id), o.version + 1)
        if completed:
            self.mark_done(o.task_id, t)
        self.own = None
        return rec

    def set_executing(self, t: int, msg_id: int) -> Optional[Reservation]:
        if self.own is None:
            return None
        r = replace(self.own, status=ResStatus.EXECUTING, timestamp=t, expiry=t + self.lease, msg_id=msg_id)
        self.own = r
        self.claims[r.task_id] = r
        return r

    # -------------------------------------------------------------- incoming claims
    def receive_claim(self, res: Reservation, t: int, protocol_intent: int = 0, use_mobility_key: bool = False) -> Outcome:
        from .conflict_resolution import mobility_winner, winner  # local import: avoid cycle

        tid = res.task_id
        if res.uav_id == self.uav_id:
            return Outcome.DUPLICATE
        if tid in self.done:
            return Outcome.DONE
        if res.msg_id in self._seen and res.status.live:
            return Outcome.DUPLICATE
        self._seen[res.msg_id] = t
        cur_epoch = self.epoch(tid)
        # ---- release / expiry records
        if not res.status.live:
            if res.version < cur_epoch:
                return Outcome.STALE
            self.epochs[tid] = res.version + 1
            ex = self.claims.get(tid)
            if ex is not None and ex.version <= res.version and ex.uav_id != self.uav_id:
                self.claims.pop(tid)
            if self.own is not None and self.own.task_id == tid and self.own.version <= res.version:
                self.own = replace(self.own, version=res.version + 1)     # re-base our live claim onto the new epoch
                self.claims[tid] = self.own
            return Outcome.RELEASED
        # ---- live claims
        if res.version < cur_epoch:
            return Outcome.STALE
        if res.expiry < t:
            return Outcome.STALE            # lease already expired when it arrived
        if res.version > cur_epoch:
            self.epochs[tid] = res.version
            if self.own is not None and self.own.task_id == tid:
                self.own = replace(self.own, version=res.version)       # same contention rules apply on the new epoch
                self.claims[tid] = self.own
            else:
                ex_cur = self.claims.get(tid)
                if ex_cur is None or ex_cur.status != ResStatus.EXECUTING:
                    self.claims.pop(tid, None)
        ex = self.claims.get(tid)
        if ex is None:
            self.claims[tid] = res
            return Outcome.ACCEPTED
        if ex.uav_id == res.uav_id:
            if self.stale_protection and res.version < ex.version:
                return Outcome.STALE
            if not self.stale_protection or (int(res.status), res.sequence_number, res.timestamp, res.expiry) >= (int(ex.status), ex.sequence_number, ex.timestamp, ex.expiry):
                self.claims[tid] = res
                return Outcome.RENEWED
            return Outcome.STALE
        # ---- genuine conflict between two different UAVs
        # Policy Protocol Head: YIELD (intent == 2) yields immediately to prevent thrashing
        own_involved = self.own is not None and self.own.task_id == tid
        if own_involved and protocol_intent == 2 and int(self.own.status) < int(ResStatus.EXECUTING):
            self.claims[tid] = res
            self.own = None
            if self.cooldown_steps > 0:
                self.yield_cooldown[tid] = t + self.cooldown_steps
            return Outcome.LOST_OWN

        # Policy Protocol Head: DEFEND (intent == 1)
        # GUARDRAIL 1: If the reservation owner is confirmed failed, DEFEND must not protect it.
        # GUARDRAIL 2: If both agents intend to DEFEND (or rival intent is unknown/DEFEND),
        # neither can override deterministic tie-breaking. Fallback to winner() to prevent mutual deadlock.
        rival_defending = (getattr(res, "protocol_intent", 0) == 1)
        rival_failed = res.uav_id in self.confirmed_failed_uavs
        own_failed = self.uav_id in self.confirmed_failed_uavs

        if own_involved and own_failed:
            self.claims[tid] = res
            self.own = None
            return Outcome.LOST_OWN

        if own_involved and protocol_intent == 1 and not rival_defending and not rival_failed and int(res.status) < int(ResStatus.EXECUTING):
            w = self.own
        else:
            w = mobility_winner(ex, res) if use_mobility_key else winner(ex, res)

        if w is res:
            self.claims[tid] = res
            if own_involved:
                self.own = None
                if self.cooldown_steps > 0:
                    self.yield_cooldown[tid] = t + self.cooldown_steps
                return Outcome.LOST_OWN
            return Outcome.REPLACED
        return Outcome.KEPT

    # -------------------------------------------------------------- periodic maintenance
    def tick(self, t: int, link_ok_since: int, msg_ids, min_confirm_window: Optional[int] = None) -> Tuple[List[Reservation], List[Tuple[str, int]]]:
        """Confirm / renew own claim, expire remote leases.

        Returns (records to broadcast, events[(name, task_id)]).
        """
        out: List[Reservation] = []
        events: List[Tuple[str, int]] = []
        o = self.own
        target_window = o.confirm_window if (o is not None and o.confirm_window > 0) else self.confirm_window
        eff_window = max(target_window, min_confirm_window) if min_confirm_window is not None else target_window
        if o is not None:
            if o.status == ResStatus.PROVISIONAL:
                if t - o.timestamp >= eff_window and link_ok_since <= o.timestamp:
                    r = replace(o, status=ResStatus.CONFIRMED, timestamp=t, expiry=t + self.lease, msg_id=next(msg_ids))
                    self.own = r
                    self.claims[o.task_id] = r
                    out.append(r)
                    events.append(("confirmed", o.task_id))
                elif t >= o.expiry:   # never confirmed (e.g. radio kept failing): give up
                    events.append(("abandon", o.task_id))
            elif t - self._last_renew >= self.renew_period:
                r = replace(o, timestamp=t, expiry=t + self.lease, msg_id=next(msg_ids), sequence_number=o.sequence_number + 1)
                self.own = r
                self.claims[o.task_id] = r
                self._last_renew = t
                out.append(r)
        for tid in self.detect_stale_reservations(t):
            events.append(("lease_expired", tid))
        return out, events

    def live_claims(self) -> List[Reservation]:
        return [c for c in self.claims.values() if c.status.live]

    def is_in_cooldown(self, tid: int, t: int) -> bool:
        """Return True if task `tid` is currently in the 8-step yield cooldown."""
        exp = self.yield_cooldown.get(tid, 0)
        if t >= exp:
            self.yield_cooldown.pop(tid, None)
            return False
        return True

    def detect_stale_reservations(self, t: int) -> List[int]:
        """Identify and purge stale remote reservations (expired, failed owner, or outdated epoch).

        P1: An EXECUTING reservation is not released solely on lease expiry unless its owner
        is confirmed failed, separating logical ownership expiry from physical task occupancy.
        """
        stale_tids: List[int] = []
        for tid, c in list(self.claims.items()):
            if c.uav_id == self.uav_id:
                continue
            owner_failed = c.uav_id in self.confirmed_failed_uavs
            if c.status == ResStatus.EXECUTING and not owner_failed:
                continue
            if t > c.expiry or owner_failed or c.version < self.epoch(tid):
                self.claims.pop(tid, None)
                stale_tids.append(tid)
        return stale_tids

    def merge_claims(self, claims: List[Reservation], t: int) -> None:
        """Order-independent, idempotent reconciliation of peer claims preserving tombstones."""
        for res in claims:
            self.receive_claim(res, t)

    def challenge_claim(
        self,
        tid: int,
        challenger_utility: float,
        t: int,
        hysteresis: float = 0.15,
        stability_window: int = 4,
    ) -> bool:
        """Transition a CONFIRMED claim to CHALLENGED only if advantage exceeds hysteresis outside stability window."""
        ex = self.claims.get(tid)
        if ex is None or ex.status != ResStatus.CONFIRMED:
            return False
        if t - ex.timestamp < stability_window:
            return False
        if challenger_utility - float(ex.bid) <= hysteresis:
            return False
        self.claims[tid] = replace(ex, status=ResStatus.CHALLENGED, timestamp=t)
        return True


def compute_adaptive_lease(
    progress: float,
    comm_uncertainty: float,
    l_min: int = 6,
    l_max: int = 24,
    theta_0: float = 0.0,
    theta_1: float = 2.0,
    theta_2: float = 2.0,
) -> int:
    """Compute adaptive lease duration L(i,t) = L_min + (L_max - L_min) * sigmoid(theta_0 + theta_1*P - theta_2*D)."""
    p = float(np.clip(progress, 0.0, 1.0))
    d = float(np.clip(comm_uncertainty, 0.0, 1.0))
    logit = theta_0 + theta_1 * p - theta_2 * d
    sig = 1.0 / (1.0 + float(np.exp(-logit)))
    return int(round(l_min + (l_max - l_min) * sig))


def confidence_weighted_utility(
    bid: float,
    confidence: float,
    energy_margin: float,
    eta: float,
    comm_risk: float,
    wb: float = 0.40,
    wc: float = 0.25,
    we: float = 0.15,
    wt: float = 0.10,
    wr: float = 0.10,
) -> float:
    """Compute calibrated confidence-weighted reservation utility U(i,j) separate from GATv2 attention."""
    c = float(np.clip(confidence, 0.0, 1.0))
    e = float(np.clip(energy_margin, 0.0, 1.0))
    t_norm = float(np.clip(eta / 100.0, 0.0, 1.0))
    r_norm = float(np.clip(comm_risk, 0.0, 1.0))
    return float(wb * bid + wc * c + we * e - wt * t_norm - wr * r_norm)


def compute_mobility_cost(
    remaining_eta: float,
    estimated_energy_cost: float,
    deadline: float,
    evaluation_step: int,
    capacity: float,
    wa: float = 0.6,
    we: float = 0.4,
) -> float:
    """Deterministic, immutable mobility cost J_stamped (lower is better)."""
    vals = (remaining_eta, estimated_energy_cost, deadline, capacity)
    if not all(np.isfinite(v) for v in vals):
        raise ValueError("Non-finite mobility snapshot input")
    if remaining_eta < 0.0 or estimated_energy_cost < 0.0 or capacity <= 0.0:
        raise ValueError("Negative mobility input or non-positive capacity")
    eta_norm = float(np.clip(remaining_eta / max(1.0, deadline - evaluation_step), 0.0, 1.0))
    eng_norm = float(np.clip(estimated_energy_cost / max(1e-6, capacity), 0.0, 1.0))
    return float(wa * eta_norm + we * eng_norm)

    def has_confirmed_conflict(self, tid: int) -> bool:
        """Return True if another UAV holds a confirmed/executing claim on `tid`."""
        c = self.claims.get(tid)
        return c is not None and c.uav_id != self.uav_id and int(c.status) >= int(ResStatus.CONFIRMED)
