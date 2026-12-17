"""Unit and integration tests for adaptive confidence-weighted reservation & CHALLENGED state."""
from uav_allocation.coordination.reservations import (
    LocalReservationTable,
    Outcome,
    Reservation,
    ResStatus,
    compute_adaptive_lease,
    confidence_weighted_utility,
)


def test_adaptive_lease_bounds_and_monotonicity():
    l_low_prog = compute_adaptive_lease(progress=0.0, comm_uncertainty=1.0, l_min=6, l_max=24)
    l_high_prog = compute_adaptive_lease(progress=1.0, comm_uncertainty=0.0, l_min=6, l_max=24)
    assert 6 <= l_low_prog <= 24
    assert 6 <= l_high_prog <= 24
    assert l_high_prog > l_low_prog


def test_confidence_weighted_utility_separation():
    u_high_conf = confidence_weighted_utility(bid=0.5, confidence=0.95, energy_margin=0.8, eta=10.0, comm_risk=0.1)
    u_low_conf = confidence_weighted_utility(bid=0.5, confidence=0.10, energy_margin=0.8, eta=10.0, comm_risk=0.1)
    assert u_high_conf > u_low_conf


def test_challenged_state_hysteresis_and_stability_window():
    tab = LocalReservationTable(0, 12, 3, 4)
    conf = Reservation(1, 1, 0.5, 0, ResStatus.CONFIRMED, timestamp=2, expiry=20, msg_id=10)
    tab.receive_claim(conf, t=3)

    # Inside stability window (t - 2 = 2 < 4) -> rejected
    assert not tab.challenge_claim(1, challenger_utility=0.9, t=4, hysteresis=0.15, stability_window=4)
    # Outside stability window, but below hysteresis (0.60 - 0.50 = 0.10 <= 0.15) -> rejected
    assert not tab.challenge_claim(1, challenger_utility=0.60, t=8, hysteresis=0.15, stability_window=4)
    # Outside stability window & above hysteresis -> transitions to CHALLENGED
    assert tab.challenge_claim(1, challenger_utility=0.80, t=8, hysteresis=0.15, stability_window=4)
    assert tab.claims[1].status == ResStatus.CHALLENGED


def test_completed_and_released_cannot_reopen():
    tab = LocalReservationTable(0, 12, 3, 4)
    tab.mark_done(tid=9, t=5)
    old_claim = Reservation(9, 2, 0.9, 0, ResStatus.CONFIRMED, timestamp=4, expiry=20, msg_id=99)
    assert tab.receive_claim(old_claim, t=6) == Outcome.DONE
    assert 9 not in tab.claims
