"""Decentralized partition reconciliation tests."""
from uav_allocation.coordination.reservations import LocalReservationTable, Reservation, ResStatus


def test_partition_reconciliation_converges():
    t1 = LocalReservationTable(10, 12, 3, 4)
    t2 = LocalReservationTable(20, 12, 3, 4)
    c1 = Reservation(7, 1, 0.4, 0, ResStatus.CONFIRMED, 2, 20, msg_id=31)
    c2 = Reservation(7, 2, 0.8, 0, ResStatus.CONFIRMED, 2, 20, msg_id=32)
    t1.receive_claim(c1, t=3)
    t2.receive_claim(c2, t=3)
    # Reconnect and exchange
    t1.merge_claims([c2], t=4)
    t2.merge_claims([c1], t=4)
    assert t1.claims[7].uav_id == t2.claims[7].uav_id == 2
