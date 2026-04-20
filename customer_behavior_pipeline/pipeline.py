from __future__ import annotations

import pandas as pd

from customer_behavior_pipeline.constants import (
    ACTIVE_EVENT_TYPES,
    ACTIVATION_COMPLETED,
    LIFECYCLE_MILESTONE_EVENTS,
    ONBOARDING_STARTED,
    PURCHASE,
    PROFILE_COMPLETED,
    USAGE_EVENT_TYPES,
)
from customer_behavior_pipeline.validation import require_columns


EVENT_COLUMNS = (
    "event_id",
    "user_id",
    "timestamp",
    "event_type",
    "channel",
    "segment",
    "onboarding_variant",
    "amount",
)

USER_COLUMNS = (
    "user_id",
    "signup_at",
    "channel",
    "segment",
    "onboarding_variant",
)


def build_daily_event_index(events: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the event stream into a daily time-indexed dataset."""

    require_columns(events, EVENT_COLUMNS, "events")
    daily = events.copy()
    daily["date"] = daily["timestamp"].dt.floor("D")

    grouped = (
        daily.groupby(["date", "channel", "onboarding_variant", "event_type"], as_index=False)
        .agg(events=("event_id", "count"), users=("user_id", "nunique"), revenue=("amount", "sum"))
        .sort_values(["date", "channel", "onboarding_variant", "event_type"])
        .reset_index(drop=True)
    )
    return grouped


def enrich_events_with_lifecycle(users: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Add signup cohort and week-number context to every event."""

    require_columns(users, USER_COLUMNS, "users")
    require_columns(events, EVENT_COLUMNS, "events")
    user_context = users[["user_id", "signup_at", "channel", "segment", "onboarding_variant"]].copy()
    user_context["cohort_week"] = cohort_week(user_context["signup_at"])

    enriched = events.merge(
        user_context,
        on=["user_id", "channel", "segment", "onboarding_variant"],
        how="left",
    )
    elapsed_days = (enriched["timestamp"].dt.floor("D") - enriched["signup_at"].dt.floor("D")).dt.days
    enriched["week_number"] = (elapsed_days // 7).clip(lower=0).astype(int)
    enriched["is_active_event"] = enriched["event_type"].isin(ACTIVE_EVENT_TYPES)
    return enriched.sort_values(["timestamp", "event_id"]).reset_index(drop=True)


def build_user_lifecycle(users: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Create one row per user with lifecycle milestones and value fields."""

    require_columns(users, USER_COLUMNS + ("acquisition_cost",), "users")
    require_columns(events, EVENT_COLUMNS, "events")
    first_events = events.pivot_table(
        index="user_id",
        columns="event_type",
        values="timestamp",
        aggfunc="min",
    )

    lifecycle = users.copy()
    lifecycle["cohort_week"] = cohort_week(lifecycle["signup_at"])

    for event_type in LIFECYCLE_MILESTONE_EVENTS:
        column = f"first_{event_type}_at"
        lifecycle[column] = _map_first_event(lifecycle["user_id"], first_events, event_type)

    events_with_weeks = enrich_events_with_lifecycle(users, events)
    usage_counts = (
        events_with_weeks[events_with_weeks["event_type"].isin(USAGE_EVENT_TYPES)]
        .groupby("user_id")
        .agg(
            usage_events=("event_id", "count"),
            active_weeks=("week_number", "nunique"),
            first_usage_at=("timestamp", "min"),
            last_usage_at=("timestamp", "max"),
        )
    )

    revenue = (
        events_with_weeks.groupby("user_id")
        .agg(total_revenue=("amount", "sum"), purchase_events=("amount", lambda values: (values > 0).sum()))
    )

    active_week_flags = (
        events_with_weeks[events_with_weeks["event_type"].isin(ACTIVE_EVENT_TYPES)]
        .assign(active=True)
        .pivot_table(index="user_id", columns="week_number", values="active", aggfunc="max", fill_value=False)
    )

    lifecycle = lifecycle.merge(usage_counts, on="user_id", how="left")
    lifecycle = lifecycle.merge(revenue, on="user_id", how="left")

    lifecycle["usage_events"] = lifecycle["usage_events"].fillna(0).astype(int)
    lifecycle["active_weeks"] = lifecycle["active_weeks"].fillna(0).astype(int)
    lifecycle["total_revenue"] = lifecycle["total_revenue"].fillna(0.0).round(2)
    lifecycle["purchase_events"] = lifecycle["purchase_events"].fillna(0).astype(int)

    lifecycle["started_onboarding"] = lifecycle[f"first_{ONBOARDING_STARTED}_at"].notna()
    lifecycle["completed_profile"] = lifecycle[f"first_{PROFILE_COMPLETED}_at"].notna()
    lifecycle["activated"] = lifecycle[f"first_{ACTIVATION_COMPLETED}_at"].notna()
    lifecycle["became_paid"] = lifecycle[f"first_{PURCHASE}_at"].notna()

    for week_number in [1, 4]:
        retained_users = active_week_flags.index[
            active_week_flags.get(week_number, pd.Series(False, index=active_week_flags.index)).astype(bool)
        ]
        lifecycle[f"retained_week_{week_number}"] = lifecycle["user_id"].isin(retained_users)

    lifecycle["days_to_activation"] = (
        lifecycle["first_activation_completed_at"] - lifecycle["signup_at"]
    ).dt.total_seconds() / 86_400
    lifecycle["days_to_activation"] = lifecycle["days_to_activation"].round(2)

    return lifecycle.sort_values("signup_at").reset_index(drop=True)


def cohort_week(series: pd.Series) -> pd.Series:
    """Return Monday-start signup cohorts for a timestamp series."""

    return series.dt.to_period("W-SUN").dt.start_time


def _map_first_event(
    user_ids: pd.Series,
    first_events: pd.DataFrame,
    event_type: str,
) -> pd.Series:
    if event_type not in first_events:
        return pd.Series(pd.NaT, index=user_ids.index)
    return user_ids.map(first_events[event_type])
