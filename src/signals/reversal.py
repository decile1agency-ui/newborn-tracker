from datetime import datetime, timezone
from src.config import settings


def check_reversal(
    listing_mark: float,
    peak_mark: float,
    peak_iv: float,
    current_mark: float,
    current_iv: float,
    current_spot: float,
    spot_4h_ago: float | None,
    expiry_date: datetime,
    has_prior_alert: bool,
) -> bool:
    if has_prior_alert:
        return False

    if listing_mark <= 0 or peak_mark <= 0 or peak_iv <= 0:
        return False

    now = datetime.now(timezone.utc)
    hours_to_expiry = (expiry_date - now).total_seconds() / 3600
    if hours_to_expiry < 12:
        return False

    if peak_mark / listing_mark < settings.spike_multiplier:
        return False

    if current_mark > peak_mark * (1 - settings.reversal_pct_off_peak):
        return False

    if current_iv > peak_iv * (1 - settings.iv_compression_pct):
        return False

    if spot_4h_ago is not None and spot_4h_ago > 0:
        spot_change = abs(current_spot - spot_4h_ago) / spot_4h_ago
        if spot_change >= 0.01:
            return False

    return True
