from __future__ import annotations

from customer_behavior_pipeline.analytics import (
    calculate_cohort_retention,
    calculate_funnel_dropoffs,
    summarize_acquisition_channels,
)
from customer_behavior_pipeline.config import SimulationConfig
from customer_behavior_pipeline.constants import ACTIVATION_COMPLETED, ONBOARDING_STARTED, SIGNED_UP
from customer_behavior_pipeline.experiments import summarize_onboarding_experiment
from customer_behavior_pipeline.pipeline import build_daily_event_index, build_user_lifecycle
from customer_behavior_pipeline.simulation import simulate_event_stream


def test_simulation_creates_reproducible_users_and_events() -> None:
    config = SimulationConfig(users=250, seed=123)
    users_a, events_a = simulate_event_stream(config)
    users_b, events_b = simulate_event_stream(config)

    assert len(users_a) == 250
    assert len(events_a) > len(users_a)
    assert users_a.equals(users_b)
    assert events_a.equals(events_b)
    assert {SIGNED_UP, ONBOARDING_STARTED, ACTIVATION_COMPLETED}.issubset(
        set(events_a["event_type"])
    )


def test_lifecycle_and_daily_index_have_expected_fields() -> None:
    users, events = simulate_event_stream(SimulationConfig(users=300, seed=7))
    daily = build_daily_event_index(events)
    lifecycle = build_user_lifecycle(users, events)

    assert {"date", "channel", "onboarding_variant", "event_type", "events"}.issubset(daily.columns)
    assert {"activated", "retained_week_1", "became_paid", "total_revenue"}.issubset(lifecycle.columns)
    assert len(lifecycle) == len(users)
    assert lifecycle["total_revenue"].ge(0).all()


def test_retention_funnel_experiment_and_channels() -> None:
    users, events = simulate_event_stream(SimulationConfig(users=400, seed=11))
    lifecycle = build_user_lifecycle(users, events)
    retention = calculate_cohort_retention(users, events, max_week=4)
    funnel = calculate_funnel_dropoffs(lifecycle)
    experiment = summarize_onboarding_experiment(lifecycle)
    channels = summarize_acquisition_channels(users, lifecycle, events)

    assert retention[retention["week_number"] == 0]["retention_rate"].eq(1.0).all()
    assert funnel.iloc[0]["step"] == SIGNED_UP
    assert set(experiment["metric"]) == {
        "activation",
        "week_1_retention",
        "week_4_retention",
        "paid_conversion",
    }
    assert experiment["p_value"].between(0, 1).all()
    assert channels["users"].sum() == len(users)
    assert channels["ltv_to_signup_cost"].notna().all()
