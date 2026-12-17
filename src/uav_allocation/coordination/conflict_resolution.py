"""Deterministic total order over competing claims on one task.

Rank = (phase, bid, -uav_id) compared lexicographically:
  1. phase   : EXECUTING > CONFIRMED > PROVISIONAL  (work already under way is never pre-empted)
  2. bid     : higher local utility wins (rounded to 6 d.p. so every node compares identical numbers)
  3. uav id  : lower id wins ties -> the order is total, so all nodes that see the same two claims agree.
"""
from __future__ import annotations

from typing import Tuple

from .reservations import Reservation


def priority_key(r: Reservation) -> Tuple[int, int, float, int]:
    """Canonical total order: (generation/version, status, bid, -uav_id)."""
    return (int(r.version), int(r.status), round(float(r.bid), 6), -int(r.uav_id))


def winner(a: Reservation, b: Reservation) -> Reservation:
    return a if priority_key(a) >= priority_key(b) else b


def mobility_priority_key(r: Reservation) -> Tuple[int, int, int, float, float, int, str]:
    """E9 order-independent key: valid EXECUTING protection first, then version, status, -J_stamped, bid, -uav_id, res_uid."""
    is_exec = 1 if int(r.status) == 3 else 0  # ResStatus.EXECUTING == 3
    return (
        is_exec,
        int(r.version),
        int(r.status),
        -round(float(r.j_stamped), 6),
        round(float(r.bid), 6),
        -int(r.uav_id),
        str(r.reservation_id),
    )


def mobility_winner(a: Reservation, b: Reservation) -> Reservation:
    return a if mobility_priority_key(a) >= mobility_priority_key(b) else b
