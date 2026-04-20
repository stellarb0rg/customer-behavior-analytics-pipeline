from __future__ import annotations

import pandas as pd
import pytest

from customer_behavior_pipeline.analytics import (
    calculate_cohort_retention,
    calculate_funnel_dropoffs,
    summarize_acquisition_channels,
    summarize_segments,
)
from customer_behavior_pipeline.constants import PURCHASE, SIGNED_UP
from customer_behavior_pipeline.pipeline import (
    build_daily_event_index,
    build_user_lifecycle,
    enrich_events_with_lifecycle,
)


def test_daily_event_index_aggregates_by_day_channel_variant_and_event(sample_events: pd.DataFrame) -> None:
    daily = build_daily_event_index(sample_events)

    signup_row = daily[
        (daily["date"] == pd.Timestamp("2024-08-01"))
        & (daily["channel"] == "organic_search")
        & (daily["onboarding_variant"] == "control_onboarding")
        & (daily["event_type"] == SIGNED_UP)
    ].iloc[0]
    purchase_row = daily[daily["event_type"] == PURCHASE].iloc[0]

    assert signup_row["events"] == 1
    assert signup_row["users"] == 1
    assert signup_row["revenue"] == 0
    assert purchase_row["date"] == pd.Timestamp("2024-08-30")
    assert purchase_row["revenue"] == 20


def test_events_are_enriched_with_cohort_and_relative_week(
    sample_users: pd.DataFrame,
    sample_events: pd.DataFrame,
) -> None:
    enriched = enrich_events_with_lifecycle(sample_users, sample_events)

    purchase = enriched[enriched["event_type"] == PURCHASE].iloc[0]

    assert purchase["cohort_week"] == pd.Timestamp("2024-07-29")
    assert purchase["week_number"] == 4
    assert purchase["is_active_event"]


def test_lifecycle_table_calculates_milestones_and_value(
    sample_users: pd.DataFrame,
    sample_events: pd.DataFrame,
) -> None:
    lifecycle = build_user_lifecycle(sample_users, sample_events).set_index("user_id")

    assert lifecycle.loc["u1", "started_onboarding"]
    assert lifecycle.loc["u1", "completed_profile"]
    assert lifecycle.loc["u1", "activated"]
    assert lifecycle.loc["u1", "retained_week_1"]
    assert lifecycle.loc["u1", "retained_week_4"]
    assert lifecycle.loc["u1", "became_paid"]
    assert lifecycle.loc["u1", "total_revenue"] == 20
    assert lifecycle.loc["u1", "purchase_events"] == 1
    assert lifecycle.loc["u1", "days_to_activation"] == pytest.approx(0.96, abs=0.01)

    assert not lifecycle.loc["u3", "started_onboarding"]
    assert not lifecycle.loc["u3", "activated"]
    assert not lifecycle.loc["u3", "retained_week_1"]
    assert lifecycle.loc["u3", "total_revenue"] == 0


def test_cohort_retention_is_exact_for_known_events(
    sample_users: pd.DataFrame,
    sample_events: pd.DataFrame,
) -> None:
    retention = calculate_cohort_retention(sample_users, sample_events, max_week=4)

    first_cohort = retention[retention["cohort_week"] == "2024-07-29"]
    second_cohort = retention[retention["cohort_week"] == "2024-08-05"]

    assert first_cohort.set_index("week_number").loc[0, "retention_rate"] == 1
    assert first_cohort.set_index("week_number").loc[1, "retention_rate"] == 1
    assert first_cohort.set_index("week_number").loc[4, "retention_rate"] == 0.5
    assert second_cohort.set_index("week_number").loc[0, "retention_rate"] == 1
    assert second_cohort.set_index("week_number").loc[1, "retention_rate"] == 0


def test_funnel_dropoffs_are_exact(sample_users: pd.DataFrame, sample_events: pd.DataFrame) -> None:
    lifecycle = build_user_lifecycle(sample_users, sample_events)
    funnel = calculate_funnel_dropoffs(lifecycle).set_index("step")

    assert funnel.loc["signed_up", "users"] == 3
    assert funnel.loc["onboarding_started", "users"] == 2
    assert funnel.loc["onboarding_started", "conversion_from_signup"] == 0.6667
    assert funnel.loc["profile_completed", "dropoff_from_previous"] == 0
    assert funnel.loc["became_paid", "users"] == 1
    assert funnel.loc["became_paid", "dropoff_from_previous"] == 0.5


def test_channel_unit_economics_are_exact(
    sample_users: pd.DataFrame,
    sample_events: pd.DataFrame,
) -> None:
    lifecycle = build_user_lifecycle(sample_users, sample_events)
    channels = summarize_acquisition_channels(sample_users, lifecycle, sample_events).set_index("channel")

    assert channels.loc["organic_search", "users"] == 2
    assert channels.loc["organic_search", "spend"] == 2
    assert channels.loc["organic_search", "observed_ltv"] == 10
    assert channels.loc["organic_search", "ltv_to_signup_cost"] == 10
    assert channels.loc["organic_search", "roi"] == 9
    assert channels.loc["paid_social", "users"] == 1
    assert channels.loc["paid_social", "ltv_to_signup_cost"] == 0


def test_segment_summary_orders_by_ltv(sample_users: pd.DataFrame, sample_events: pd.DataFrame) -> None:
    lifecycle = build_user_lifecycle(sample_users, sample_events)
    segments = summarize_segments(lifecycle)

    assert segments.iloc[0]["segment"] == "consumer"
    assert set(segments["segment"]) == {"consumer", "small_business"}

