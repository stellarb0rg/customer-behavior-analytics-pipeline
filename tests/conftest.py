from __future__ import annotations

import pandas as pd
import pytest

from customer_behavior_pipeline.constants import (
    ACTIVATION_COMPLETED,
    FEATURE_USED,
    ONBOARDING_STARTED,
    PROFILE_COMPLETED,
    PURCHASE,
    SESSION_STARTED,
    SIGNED_UP,
)


@pytest.fixture
def sample_users() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "user_id": "u1",
                "signup_at": pd.Timestamp("2024-08-01 10:00:00"),
                "signup_date": "2024-08-01",
                "channel": "organic_search",
                "segment": "consumer",
                "onboarding_variant": "control_onboarding",
                "acquisition_cost": 1.00,
            },
            {
                "user_id": "u2",
                "signup_at": pd.Timestamp("2024-08-01 11:00:00"),
                "signup_date": "2024-08-01",
                "channel": "organic_search",
                "segment": "small_business",
                "onboarding_variant": "guided_onboarding",
                "acquisition_cost": 1.00,
            },
            {
                "user_id": "u3",
                "signup_at": pd.Timestamp("2024-08-08 09:00:00"),
                "signup_date": "2024-08-08",
                "channel": "paid_social",
                "segment": "consumer",
                "onboarding_variant": "control_onboarding",
                "acquisition_cost": 4.00,
            },
        ]
    )


@pytest.fixture
def sample_events() -> pd.DataFrame:
    rows = [
        event("e1", "u1", "2024-08-01 10:00:00", SIGNED_UP, "organic_search", "consumer", "control_onboarding"),
        event(
            "e2",
            "u1",
            "2024-08-01 10:30:00",
            ONBOARDING_STARTED,
            "organic_search",
            "consumer",
            "control_onboarding",
        ),
        event(
            "e3",
            "u1",
            "2024-08-01 12:00:00",
            PROFILE_COMPLETED,
            "organic_search",
            "consumer",
            "control_onboarding",
        ),
        event(
            "e4",
            "u1",
            "2024-08-02 09:00:00",
            ACTIVATION_COMPLETED,
            "organic_search",
            "consumer",
            "control_onboarding",
        ),
        event(
            "e5",
            "u1",
            "2024-08-09 09:00:00",
            SESSION_STARTED,
            "organic_search",
            "consumer",
            "control_onboarding",
            session_id="s1",
        ),
        event(
            "e6",
            "u1",
            "2024-08-09 09:05:00",
            FEATURE_USED,
            "organic_search",
            "consumer",
            "control_onboarding",
            session_id="s1",
            feature_name="dashboard",
        ),
        event(
            "e7",
            "u1",
            "2024-08-30 12:00:00",
            PURCHASE,
            "organic_search",
            "consumer",
            "control_onboarding",
            amount=20.00,
        ),
        event(
            "e8",
            "u2",
            "2024-08-01 11:00:00",
            SIGNED_UP,
            "organic_search",
            "small_business",
            "guided_onboarding",
        ),
        event(
            "e9",
            "u2",
            "2024-08-01 11:20:00",
            ONBOARDING_STARTED,
            "organic_search",
            "small_business",
            "guided_onboarding",
        ),
        event(
            "e10",
            "u2",
            "2024-08-01 13:00:00",
            PROFILE_COMPLETED,
            "organic_search",
            "small_business",
            "guided_onboarding",
        ),
        event(
            "e11",
            "u2",
            "2024-08-03 09:00:00",
            ACTIVATION_COMPLETED,
            "organic_search",
            "small_business",
            "guided_onboarding",
        ),
        event(
            "e12",
            "u2",
            "2024-08-09 10:00:00",
            SESSION_STARTED,
            "organic_search",
            "small_business",
            "guided_onboarding",
            session_id="s2",
        ),
        event("e13", "u3", "2024-08-08 09:00:00", SIGNED_UP, "paid_social", "consumer", "control_onboarding"),
    ]
    return pd.DataFrame(rows).assign(timestamp=lambda frame: pd.to_datetime(frame["timestamp"]))


def event(
    event_id: str,
    user_id: str,
    timestamp: str,
    event_type: str,
    channel: str,
    segment: str,
    variant: str,
    *,
    session_id: str | None = None,
    feature_name: str | None = None,
    amount: float = 0.0,
) -> dict[str, object]:
    return {
        "event_id": event_id,
        "user_id": user_id,
        "timestamp": timestamp,
        "event_type": event_type,
        "channel": channel,
        "segment": segment,
        "onboarding_variant": variant,
        "session_id": session_id,
        "feature_name": feature_name,
        "amount": amount,
    }

