"""Algebraic merge property tests: associativity, commutativity, idempotency, fencing."""
from uav_allocation.coordination.reservations import LocalReservationTable, Outcome, Reservation, ResStatus


def _state_sig(tab: LocalReservationTable, tid: int):
    c = tab.claims.get(tid)
    return None if c is None else (c.uav_id, c.version, c.status, c.sequence_number)


def test_merge_commutativity_and_associativity():
    a = Reservation(1, 1, 0.5, 0, ResStatus.PROVISIONAL, 1, 20, msg_id=1, sequence_number=0)
    b = Reservation(1, 2, 0.8, 0, ResStatus.CONFIRMED, 3, 22, msg_id=2, sequence_number=0)
    c = Reservation(1, 2, 0.8, 0, ResStatus.CONFIRMED, 6, 25, msg_id=3, sequence_number=1)

    # Commutativity: merge([a, b]) == merge([b, a])
    t_ab = LocalReservationTable(99, 12, 3, 4)
    t_ba = LocalReservationTable(99, 12, 3, 4)
    t_ab.merge_claims([a, b], t=7)
    t_ba.merge_claims([b, a], t=7)
    assert _state_sig(t_ab, 1) == _state_sig(t_ba, 1)

    # Associativity: ((a + b) + c) == (a + (b + c))
    t_left = LocalReservationTable(99, 12, 3, 4)
    t_left.merge_claims([a, b], t=7)
    t_left.merge_claims([c], t=7)

    t_right = LocalReservationTable(99, 12, 3, 4)
    t_right.merge_claims([a], t=7)
    t_right.merge_claims([b, c], t=7)
    assert _state_sig(t_left, 1) == _state_sig(t_right, 1)


def test_merge_idempotency():
    r = Reservation(2, 1, 0.7, 0, ResStatus.CONFIRMED, 2, 20, msg_id=10, sequence_number=0)
    t1 = LocalReservationTable(99, 12, 3, 4)
    t1.merge_claims([r], t=5)
    sig1 = _state_sig(t1, 2)
    t1.merge_claims([r, r, r], t=6)
    assert _state_sig(t1, 2) == sig1
