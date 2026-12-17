"""Distributed convergence, tombstone, fencing, and property-based tests."""
import random

from uav_allocation.coordination.reservations import (
    LocalReservationTable,
    Outcome,
    Reservation,
    ResStatus,
)


def test_simultaneous_claims_converge():
    t0 = LocalReservationTable(0, 12, 3, 4)
    t1 = LocalReservationTable(1, 12, 3, 4)
    r0 = t0.request(1, bid=0.6, t=1, msg_id=10)
    r1 = t1.request(1, bid=0.9, t=1, msg_id=11)
    t0.receive_claim(r1, t=2)
    t1.receive_claim(r0, t=2)
    assert t0.claims[1].uav_id == t1.claims[1].uav_id == 1


def test_message_reordering_and_duplicate_delivery():
    r_a = Reservation(1, 1, 0.5, 0, ResStatus.PROVISIONAL, 1, 13, msg_id=101, sequence_number=0, res_uid="1:1:0")
    r_b = Reservation(1, 1, 0.5, 0, ResStatus.CONFIRMED, 4, 16, msg_id=102, sequence_number=1, res_uid="1:1:0")

    t_in_order = LocalReservationTable(0, 12, 3, 4)
    t_in_order.merge_claims([r_a, r_b, r_b], t=5)

    t_reordered = LocalReservationTable(0, 12, 3, 4)
    t_reordered.merge_claims([r_b, r_a, r_a], t=5)

    assert t_in_order.claims[1] == t_reordered.claims[1]
    assert t_in_order.claims[1].status == ResStatus.CONFIRMED


def test_delayed_renewal_cannot_overwrite_newer_generation():
    tab = LocalReservationTable(0, 12, 3, 4)
    gen1 = Reservation(2, 1, 0.8, version=1, status=ResStatus.CONFIRMED, timestamp=10, expiry=22, msg_id=201, sequence_number=1)
    old_gen0 = Reservation(2, 1, 0.8, version=0, status=ResStatus.CONFIRMED, timestamp=12, expiry=24, msg_id=202, sequence_number=2)
    assert tab.receive_claim(gen1, t=13) == Outcome.ACCEPTED
    assert tab.receive_claim(old_gen0, t=14) == Outcome.STALE
    assert tab.claims[2].version == 1


def test_tombstone_preservation_blocks_resurrection():
    tab = LocalReservationTable(0, 12, 3, 4)
    tab.mark_done(tid=4, t=5)
    old_live = Reservation(4, 2, 0.9, version=0, status=ResStatus.CONFIRMED, timestamp=4, expiry=20, msg_id=301)
    assert tab.receive_claim(old_live, t=6) == Outcome.DONE
    assert 4 not in tab.claims


def test_executing_owner_protected_until_confirmed_failed():
    tab = LocalReservationTable(0, 12, 3, 4)
    exec_claim = Reservation(5, 2, 0.9, version=0, status=ResStatus.EXECUTING, timestamp=1, expiry=10, msg_id=401)
    tab.receive_claim(exec_claim, t=2)
    # Lease expired at t=15, but UAV 2 is NOT confirmed failed -> protected
    assert tab.detect_stale_reservations(t=15) == []
    assert 5 in tab.claims
    # Once UAV 2 is confirmed failed -> released
    tab.confirmed_failed_uavs.add(2)
    assert tab.detect_stale_reservations(t=15) == [5]
    assert 5 not in tab.claims


def test_cooldown_configurability():
    tab0 = LocalReservationTable(0, 12, 3, 4)
    tab0.cooldown_steps = 0
    tab0.request(1, 0.3, t=1, msg_id=501)
    rival = Reservation(1, 2, 0.9, 0, ResStatus.PROVISIONAL, 1, 13, msg_id=502)
    tab0.receive_claim(rival, t=2)
    assert not tab0.is_in_cooldown(1, t=2)

    tab8 = LocalReservationTable(0, 12, 3, 4)
    tab8.cooldown_steps = 8
    tab8.request(1, 0.3, t=1, msg_id=503)
    tab8.receive_claim(rival, t=2)
    assert tab8.is_in_cooldown(1, t=9)
    assert not tab8.is_in_cooldown(1, t=10)


def test_property_based_replica_convergence():
    events = [
        Reservation(10, 1, 0.5, 0, ResStatus.PROVISIONAL, 1, 20, msg_id=601, sequence_number=0),
        Reservation(10, 2, 0.7, 0, ResStatus.PROVISIONAL, 1, 20, msg_id=602, sequence_number=0),
        Reservation(10, 2, 0.7, 0, ResStatus.CONFIRMED, 4, 24, msg_id=603, sequence_number=1),
        Reservation(11, 3, 0.8, 0, ResStatus.CONFIRMED, 2, 22, msg_id=604, sequence_number=0),
        Reservation(11, 3, 0.8, 0, ResStatus.RELEASED, 6, 22, msg_id=605, sequence_number=1),
    ]
    rng = random.Random(42)
    replicas = [LocalReservationTable(i + 100, 12, 3, 4) for i in range(5)]
    for rep in replicas:
        shuffled = events + events[:2]  # include duplicates
        rng.shuffle(shuffled)
        rep.merge_claims(shuffled, t=7)

    canonical_10 = {(r.claims[10].uav_id, r.claims[10].status) for r in replicas}
    canonical_11 = {11 in r.claims for r in replicas}
    assert len(canonical_10) == 1
    assert canonical_11 == {False}
