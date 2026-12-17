"""Message ordering and idempotency tests."""
from uav_allocation.coordination.reservations import LocalReservationTable, Outcome, Reservation, ResStatus


def test_duplicate_and_out_of_order_delivery():
    tab = LocalReservationTable(0, 12, 3, 4)
    r1 = Reservation(8, 1, 0.6, 0, ResStatus.PROVISIONAL, 1, 15, msg_id=41, sequence_number=0)
    r2 = Reservation(8, 1, 0.6, 0, ResStatus.CONFIRMED, 4, 18, msg_id=42, sequence_number=1)
    assert tab.receive_claim(r2, t=5) == Outcome.ACCEPTED
    assert tab.receive_claim(r1, t=6) == Outcome.STALE
    assert tab.receive_claim(r2, t=7) == Outcome.DUPLICATE
    assert tab.claims[8].status == ResStatus.CONFIRMED
