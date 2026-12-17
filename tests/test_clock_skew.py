"""Clock-skew resilience tests."""
from uav_allocation.coordination.reservations import LocalReservationTable, Outcome, Reservation, ResStatus


def test_clock_skew_does_not_override_generation():
    tab = LocalReservationTable(0, 12, 3, 4)
    r_gen1 = Reservation(3, 1, 0.7, version=1, status=ResStatus.CONFIRMED, timestamp=5, expiry=20, msg_id=21, sequence_number=0)
    r_gen0_skewed = Reservation(3, 2, 0.9, version=0, status=ResStatus.CONFIRMED, timestamp=50, expiry=65, msg_id=22, sequence_number=0)
    assert tab.receive_claim(r_gen1, t=6) == Outcome.ACCEPTED
    assert tab.receive_claim(r_gen0_skewed, t=7) == Outcome.STALE
    assert tab.claims[3].uav_id == 1
