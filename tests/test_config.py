from __future__ import annotations

import pytest

from customer_behavior_pipeline.config import ChannelProfile, SimulationConfig


def test_config_rejects_invalid_user_count() -> None:
    with pytest.raises(ValueError, match="users"):
        SimulationConfig(users=0)


def test_config_rejects_bad_variant_weights() -> None:
    with pytest.raises(ValueError, match="sum to 1.0"):
        SimulationConfig(variant_assignment=(0.7, 0.7))


def test_channel_profile_rejects_invalid_costs() -> None:
    with pytest.raises(ValueError, match="cost_per_signup"):
        ChannelProfile(
            share=0.2,
            cost_per_signup=-1,
            activation_lift=0,
            retention_lift=0,
            arpu_multiplier=1,
        )

