from datetime import datetime, timezone, timedelta
from unittest.mock import patch
from src.signals.reversal import check_reversal


def _future(hours: int = 24) -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=hours)


def test_reversal_fires_on_valid_signal():
    assert check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_blocked_by_prior_alert():
    assert not check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=True,
    )


def test_blocked_by_insufficient_spike():
    assert not check_reversal(
        listing_mark=10.0,
        peak_mark=20.0,
        peak_iv=80.0,
        current_mark=10.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_blocked_by_price_still_near_peak():
    assert not check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=25.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_blocked_by_iv_still_high():
    assert not check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=70.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_blocked_by_spot_move():
    assert not check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2600.0,
        spot_4h_ago=2500.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_blocked_by_expiry_too_close():
    assert not check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(6),
        has_prior_alert=False,
    )


def test_zero_listing_mark_returns_false():
    assert not check_reversal(
        listing_mark=0.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_none_spot_4h_ago_still_fires():
    assert check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=None,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_exact_boundary_spike_multiplier():
    assert check_reversal(
        listing_mark=10.0,
        peak_mark=30.0,
        peak_iv=80.0,
        current_mark=17.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(24),
        has_prior_alert=False,
    )


def test_exact_boundary_expiry_12h():
    assert check_reversal(
        listing_mark=10.0,
        peak_mark=35.0,
        peak_iv=80.0,
        current_mark=18.0,
        current_iv=55.0,
        current_spot=2500.0,
        spot_4h_ago=2498.0,
        expiry_date=_future(13),
        has_prior_alert=False,
    )
