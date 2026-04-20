from __future__ import annotations

from dataclasses import asdict

import numpy as np
import pandas as pd

from customer_behavior_pipeline.config import SEGMENT_PROFILES, SimulationConfig
from customer_behavior_pipeline.constants import (
    ACTIVATION_COMPLETED,
    FEATURE_NAMES,
    FEATURE_USED,
    ONBOARDING_STARTED,
    PROFILE_COMPLETED,
    PURCHASE,
    SESSION_STARTED,
    SIGNED_UP,
)


def simulate_event_stream(config: SimulationConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate synthetic users and product events.

    The simulator intentionally creates realistic differences across channels,
    customer segments, and onboarding variants so the downstream analyses have
    useful signal to measure.
    """

    rng = np.random.default_rng(config.seed)
    start = pd.Timestamp(config.start_date)

    channel_names = list(config.channels)
    channel_weights = _normalise([config.channels[name].share for name in channel_names])
    segment_names = list(SEGMENT_PROFILES)
    segment_weights = _normalise([SEGMENT_PROFILES[name]["share"] for name in segment_names])

    user_rows: list[dict[str, object]] = []
    event_rows: list[dict[str, object]] = []
    event_counter = 1

    for user_number in range(1, config.users + 1):
        user_id = f"u_{user_number:06d}"
        channel = str(rng.choice(channel_names, p=channel_weights))
        segment = str(rng.choice(segment_names, p=segment_weights))
        variant = str(rng.choice(config.variants, p=config.variant_assignment))

        signup_day = int(rng.integers(0, min(config.signup_window_days, config.sim_days)))
        signup_at = start + pd.Timedelta(days=signup_day, hours=int(rng.integers(0, 24)))
        channel_profile = config.channels[channel]
        segment_profile = SEGMENT_PROFILES[segment]

        user_rows.append(
            {
                "user_id": user_id,
                "signup_at": signup_at,
                "signup_date": signup_at.date().isoformat(),
                "channel": channel,
                "segment": segment,
                "onboarding_variant": variant,
                "acquisition_cost": round(channel_profile.cost_per_signup, 2),
            }
        )

        event_counter = _append_event(
            event_rows,
            event_counter,
            user_id,
            signup_at,
            SIGNED_UP,
            channel,
            segment,
            variant,
        )

        onboarding_started = rng.random() < _onboarding_start_probability(
            channel_profile.activation_lift,
            segment_profile["activation_lift"],
        )

        if not onboarding_started:
            continue

        onboarding_at = signup_at + pd.Timedelta(minutes=int(rng.integers(10, 240)))
        event_counter = _append_event(
            event_rows,
            event_counter,
            user_id,
            onboarding_at,
            ONBOARDING_STARTED,
            channel,
            segment,
            variant,
        )

        guided_activation_lift = _treatment_lift(
            config,
            variant,
            config.guided_activation_lift,
        )
        profile_completed = rng.random() < _profile_completion_probability(
            guided_activation_lift,
            channel_profile.activation_lift,
        )

        if not profile_completed:
            continue

        profile_at = onboarding_at + pd.Timedelta(hours=int(rng.integers(1, 28)))
        event_counter = _append_event(
            event_rows,
            event_counter,
            user_id,
            profile_at,
            PROFILE_COMPLETED,
            channel,
            segment,
            variant,
        )

        activated = rng.random() < _activation_probability(
            config.base_activation_rate,
            guided_activation_lift,
            channel_profile.activation_lift,
            segment_profile["activation_lift"],
        )

        if not activated:
            continue

        activation_at = profile_at + pd.Timedelta(hours=int(rng.integers(2, 72)))
        event_counter = _append_event(
            event_rows,
            event_counter,
            user_id,
            activation_at,
            ACTIVATION_COMPLETED,
            channel,
            segment,
            variant,
        )

        retention_lift = _retention_lift(
            config,
            variant,
            channel_profile.retention_lift,
            segment_profile["retention_lift"],
        )
        arpu_multiplier = channel_profile.arpu_multiplier * segment_profile["arpu_multiplier"]
        became_paid = rng.random() < _clip_probability(0.22 + retention_lift * 0.8)
        first_paid_week = int(rng.integers(1, 5)) if became_paid else None

        for week_number in range(0, config.max_retention_week + 1):
            week_start = signup_at + pd.Timedelta(days=week_number * 7)
            if week_start > start + pd.Timedelta(days=config.sim_days):
                break

            active_probability = _weekly_active_probability(
                week_number,
                retention_lift,
                config.weekly_retention_decay,
            )

            if rng.random() >= active_probability:
                continue

            sessions = _session_count(rng, segment)
            for session_number in range(sessions):
                session_at = week_start + pd.Timedelta(
                    days=int(rng.integers(0, 7)),
                    hours=int(rng.integers(8, 23)),
                    minutes=int(rng.integers(0, 60)),
                )
                if session_at > start + pd.Timedelta(days=config.sim_days):
                    continue

                session_id = f"s_{user_id}_{week_number}_{session_number}"
                event_counter = _append_event(
                    event_rows,
                    event_counter,
                    user_id,
                    session_at,
                    SESSION_STARTED,
                    channel,
                    segment,
                    variant,
                    session_id=session_id,
                )

                feature_count = max(1, int(rng.poisson(1.7)))
                for feature_index in range(feature_count):
                    event_counter = _append_event(
                        event_rows,
                        event_counter,
                        user_id,
                        session_at + pd.Timedelta(minutes=5 + feature_index * 7),
                        FEATURE_USED,
                        channel,
                        segment,
                        variant,
                        session_id=session_id,
                        feature_name=str(
                            rng.choice(FEATURE_NAMES)
                        ),
                    )

            if became_paid and first_paid_week is not None and week_number >= first_paid_week:
                purchase_chance = _clip_probability(0.42 + retention_lift)
                if rng.random() < purchase_chance:
                    amount = _purchase_amount(rng, arpu_multiplier, week_number)
                    event_counter = _append_event(
                        event_rows,
                        event_counter,
                        user_id,
                        week_start + pd.Timedelta(days=int(rng.integers(0, 7)), hours=12),
                        PURCHASE,
                        channel,
                        segment,
                        variant,
                        amount=round(amount, 2),
                    )

    users = pd.DataFrame(user_rows)
    events = pd.DataFrame(event_rows).sort_values("timestamp").reset_index(drop=True)
    users["signup_at"] = pd.to_datetime(users["signup_at"])
    events["timestamp"] = pd.to_datetime(events["timestamp"])
    return users, events


def simulation_metadata(config: SimulationConfig) -> dict[str, object]:
    """Return serialisable metadata useful for documenting generated runs."""

    return {
        "users": config.users,
        "start_date": config.start_date,
        "sim_days": config.sim_days,
        "signup_window_days": config.signup_window_days,
        "seed": config.seed,
        "variants": list(config.variants),
        "channels": {name: asdict(profile) for name, profile in config.channels.items()},
    }


def _append_event(
    rows: list[dict[str, object]],
    counter: int,
    user_id: str,
    timestamp: pd.Timestamp,
    event_type: str,
    channel: str,
    segment: str,
    variant: str,
    *,
    session_id: str | None = None,
    feature_name: str | None = None,
    amount: float = 0.0,
) -> int:
    rows.append(
        {
            "event_id": f"e_{counter:08d}",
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
    )
    return counter + 1


def _normalise(values: list[float]) -> np.ndarray:
    weights = np.array(values, dtype=float)
    return weights / weights.sum()


def _treatment_lift(config: SimulationConfig, variant: str, lift: float) -> float:
    return lift if variant == config.variants[1] else 0.0


def _onboarding_start_probability(channel_lift: float, segment_lift: float) -> float:
    return _clip_probability(0.86 + channel_lift * 0.4 + segment_lift * 0.3)


def _profile_completion_probability(guided_lift: float, channel_lift: float) -> float:
    return _clip_probability(0.74 + guided_lift * 0.55 + channel_lift * 0.5)


def _activation_probability(
    base_rate: float,
    guided_lift: float,
    channel_lift: float,
    segment_lift: float,
) -> float:
    return _clip_probability(base_rate + guided_lift + channel_lift + segment_lift)


def _retention_lift(
    config: SimulationConfig,
    variant: str,
    channel_lift: float,
    segment_lift: float,
) -> float:
    return channel_lift + segment_lift + _treatment_lift(config, variant, config.guided_retention_lift)


def _weekly_active_probability(
    week_number: int,
    retention_lift: float,
    weekly_decay: float,
) -> float:
    if week_number == 0:
        return 0.94
    return _clip_probability(0.68 + retention_lift - weekly_decay * np.log1p(week_number))


def _session_count(rng: np.random.Generator, segment: str) -> int:
    enterprise_session_lift = 0.2 if segment == "enterprise" else 0.0
    return max(1, int(rng.poisson(2.1 + enterprise_session_lift)))


def _purchase_amount(
    rng: np.random.Generator,
    arpu_multiplier: float,
    week_number: int,
) -> float:
    expansion_factor = 1.0 + week_number / 24.0
    return float(rng.gamma(shape=2.2, scale=18.0) * arpu_multiplier * expansion_factor)


def _clip_probability(value: float) -> float:
    return float(np.clip(value, 0.02, 0.98))
