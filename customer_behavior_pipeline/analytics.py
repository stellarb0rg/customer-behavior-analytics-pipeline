from __future__ import annotations

import numpy as np
import pandas as pd

from customer_behavior_pipeline.constants import ACTIVE_EVENT_TYPES, FUNNEL_STEPS
from customer_behavior_pipeline.pipeline import cohort_week, enrich_events_with_lifecycle
from customer_behavior_pipeline.validation import require_columns


def calculate_cohort_retention(
    users: pd.DataFrame,
    events: pd.DataFrame,
    *,
    max_week: int = 8,
) -> pd.DataFrame:
    """Calculate weekly retention by signup cohort."""

    require_columns(users, ("user_id", "signup_at", "channel", "segment", "onboarding_variant"), "users")
    require_columns(events, ("user_id", "event_type", "timestamp"), "events")
    user_context = users[["user_id", "signup_at", "channel", "segment", "onboarding_variant"]].copy()
    user_context["cohort_week"] = cohort_week(user_context["signup_at"])

    enriched = enrich_events_with_lifecycle(users, events)
    active = enriched[
        enriched["event_type"].isin(ACTIVE_EVENT_TYPES)
        & enriched["week_number"].between(0, max_week)
    ]

    cohort_sizes = user_context.groupby("cohort_week")["user_id"].nunique().rename("cohort_users")
    retained_counts = (
        active.groupby(["cohort_week", "week_number"])["user_id"]
        .nunique()
        .rename("retained_users")
    )

    index = pd.MultiIndex.from_product(
        [cohort_sizes.index, range(max_week + 1)],
        names=["cohort_week", "week_number"],
    )
    retention = retained_counts.reindex(index, fill_value=0).reset_index()
    retention = retention.merge(cohort_sizes.reset_index(), on="cohort_week", how="left")
    retention.loc[retention["week_number"] == 0, "retained_users"] = retention.loc[
        retention["week_number"] == 0, "cohort_users"
    ]
    retention["retention_rate"] = (
        retention["retained_users"] / retention["cohort_users"]
    ).round(4)
    retention["cohort_week"] = retention["cohort_week"].dt.date.astype(str)
    return retention.sort_values(["cohort_week", "week_number"]).reset_index(drop=True)


def build_retention_matrix(retention: pd.DataFrame) -> pd.DataFrame:
    """Return a cohort x week retention-rate matrix."""

    return retention.pivot(index="cohort_week", columns="week_number", values="retention_rate").sort_index()


def calculate_funnel_dropoffs(lifecycle: pd.DataFrame) -> pd.DataFrame:
    """Calculate lifecycle funnel conversion and drop-off rates."""

    required_columns = [column for _, column in FUNNEL_STEPS if column is not None]
    require_columns(lifecycle, ("user_id", *required_columns), "lifecycle")
    total = len(lifecycle)
    steps = [
        (step_name, total if column is None else int(lifecycle[column].sum()))
        for step_name, column in FUNNEL_STEPS
    ]

    rows: list[dict[str, object]] = []
    previous_users = total
    for step, users in steps:
        conversion_from_signup = users / total if total else 0.0
        conversion_from_previous = users / previous_users if previous_users else 0.0
        rows.append(
            {
                "step": step,
                "users": users,
                "conversion_from_signup": round(conversion_from_signup, 4),
                "conversion_from_previous": round(conversion_from_previous, 4),
                "dropoff_from_previous": round(1 - conversion_from_previous, 4),
            }
        )
        previous_users = users

    return pd.DataFrame(rows)


def summarize_acquisition_channels(
    users: pd.DataFrame,
    lifecycle: pd.DataFrame,
    events: pd.DataFrame,
) -> pd.DataFrame:
    """Evaluate channel quality through activation, retention, CAC, and LTV."""

    require_columns(users, ("user_id", "signup_at", "channel", "segment", "onboarding_variant"), "users")
    require_columns(
        lifecycle,
        (
            "user_id",
            "channel",
            "acquisition_cost",
            "activated",
            "became_paid",
            "total_revenue",
        ),
        "lifecycle",
    )
    enriched = enrich_events_with_lifecycle(users, events)
    active_week_4 = (
        enriched[
            enriched["event_type"].isin(ACTIVE_EVENT_TYPES)
            & (enriched["week_number"] == 4)
        ]
        .groupby("channel")["user_id"]
        .nunique()
        .rename("week_4_active_users")
    )

    grouped = (
        lifecycle.groupby("channel")
        .agg(
            users=("user_id", "nunique"),
            spend=("acquisition_cost", "sum"),
            activated_users=("activated", "sum"),
            paid_users=("became_paid", "sum"),
            observed_revenue=("total_revenue", "sum"),
            average_revenue_per_user=("total_revenue", "mean"),
        )
        .merge(active_week_4, on="channel", how="left")
        .fillna({"week_4_active_users": 0})
        .reset_index()
    )

    grouped["activation_rate"] = grouped["activated_users"] / grouped["users"]
    grouped["paid_conversion_rate"] = grouped["paid_users"] / grouped["users"]
    grouped["week_4_retention_rate"] = grouped["week_4_active_users"] / grouped["users"]
    grouped["cost_per_signup"] = grouped["spend"] / grouped["users"]
    grouped["cac_per_activated_user"] = _safe_divide(grouped["spend"], grouped["activated_users"])
    grouped["cac_per_paid_user"] = _safe_divide(grouped["spend"], grouped["paid_users"])
    grouped["observed_ltv"] = grouped["average_revenue_per_user"]
    grouped["ltv_to_signup_cost"] = _safe_divide(grouped["observed_ltv"], grouped["cost_per_signup"])
    grouped["roi"] = _safe_divide(grouped["observed_revenue"] - grouped["spend"], grouped["spend"])

    round_columns = [
        "spend",
        "observed_revenue",
        "average_revenue_per_user",
        "activation_rate",
        "paid_conversion_rate",
        "week_4_retention_rate",
        "cost_per_signup",
        "cac_per_activated_user",
        "cac_per_paid_user",
        "observed_ltv",
        "ltv_to_signup_cost",
        "roi",
    ]
    grouped[round_columns] = grouped[round_columns].round(4)
    return grouped.sort_values("ltv_to_signup_cost", ascending=False).reset_index(drop=True)


def summarize_segments(lifecycle: pd.DataFrame) -> pd.DataFrame:
    """Summarize core lifecycle metrics by customer segment."""

    require_columns(
        lifecycle,
        (
            "segment",
            "user_id",
            "activated",
            "retained_week_1",
            "became_paid",
            "total_revenue",
            "days_to_activation",
        ),
        "lifecycle",
    )
    summary = (
        lifecycle.groupby("segment")
        .agg(
            users=("user_id", "nunique"),
            activation_rate=("activated", "mean"),
            week_1_retention=("retained_week_1", "mean"),
            paid_conversion_rate=("became_paid", "mean"),
            observed_ltv=("total_revenue", "mean"),
            median_days_to_activation=("days_to_activation", "median"),
        )
        .reset_index()
        .sort_values("observed_ltv", ascending=False)
    )
    metric_columns = [
        "activation_rate",
        "week_1_retention",
        "paid_conversion_rate",
        "observed_ltv",
        "median_days_to_activation",
    ]
    summary[metric_columns] = summary[metric_columns].round(4)
    return summary


def _safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    denominator = denominator.replace(0, np.nan)
    return numerator / denominator
