"""Property-based reservation invariant tests."""
from uav_allocation.coordination.reservations import LocalReservationTable, Outcome, Reservation, ResStatus


def test_stale_update_safety_property():
    tab = LocalReservationTable(0, 12, 3, 4)
    r_v1 = Reservation(1, 2, 0.8, version=1, status=ResStatus.CONFIRMED, timestamp=5, expiry=20, msg_id=10, sequence_number=1)
    r_v0 = Reservation(1, 2, 0.9, version=0, status=ResStatus.CONFIRMED, timestamp=8, expiry=25, msg_id=11, sequence_number=2)
    assert tab.receive_claim(r_v1, t=6) == Outcome.ACCEPTED
    assert tab.receive_claim(r_v0, t=9) == Outcome.STALE
    assert tab.claims[1].version == 1
