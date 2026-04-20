from __future__ import annotations

from dataclasses import dataclass, field
from math import isclose
from pathlib import Path


@dataclass(frozen=True)
class ChannelProfile:
    """Acquisition channel assumptions used by the simulator."""

    share: float
    cost_per_signup: float
    activation_lift: float
    retention_lift: float
    arpu_multiplier: float

    def __post_init__(self) -> None:
        if self.share <= 0:
            raise ValueError("Channel share must be positive.")
        if self.cost_per_signup < 0:
            raise ValueError("Channel cost_per_signup cannot be negative.")
        if self.arpu_multiplier <= 0:
            raise ValueError("Channel arpu_multiplier must be positive.")


@dataclass(frozen=True)
class SimulationConfig:
    """Controls synthetic event generation and output locations."""

    users: int = 5_000
    start_date: str = "2024-08-01"
    sim_days: int = 120
    signup_window_days: int = 75
    seed: int = 42
    output_dir: Path = Path("outputs")
    raw_data_dir: Path = Path("data/raw")
    processed_data_dir: Path = Path("data/processed")
    report_dir: Path = Path("reports")
    variants: tuple[str, str] = ("control_onboarding", "guided_onboarding")
    variant_assignment: tuple[float, float] = (0.5, 0.5)
    base_activation_rate: float = 0.42
    guided_activation_lift: float = 0.08
    guided_retention_lift: float = 0.035
    weekly_retention_decay: float = 0.09
    max_retention_week: int = 8
    channels: dict[str, ChannelProfile] = field(
        default_factory=lambda: {
            "organic_search": ChannelProfile(
                share=0.30,
                cost_per_signup=1.80,
                activation_lift=0.035,
                retention_lift=0.035,
                arpu_multiplier=1.00,
            ),
            "paid_social": ChannelProfile(
                share=0.25,
                cost_per_signup=8.25,
                activation_lift=-0.025,
                retention_lift=-0.040,
                arpu_multiplier=0.88,
            ),
            "referral": ChannelProfile(
                share=0.20,
                cost_per_signup=3.50,
                activation_lift=0.065,
                retention_lift=0.070,
                arpu_multiplier=1.12,
            ),
            "marketplace_ads": ChannelProfile(
                share=0.15,
                cost_per_signup=11.00,
                activation_lift=-0.045,
                retention_lift=-0.015,
                arpu_multiplier=0.96,
            ),
            "partner_webinar": ChannelProfile(
                share=0.10,
                cost_per_signup=6.75,
                activation_lift=0.055,
                retention_lift=0.055,
                arpu_multiplier=1.22,
            ),
        }
    )

    def __post_init__(self) -> None:
        if self.users <= 0:
            raise ValueError("users must be positive.")
        if self.sim_days <= 0:
            raise ValueError("sim_days must be positive.")
        if self.signup_window_days <= 0:
            raise ValueError("signup_window_days must be positive.")
        if self.max_retention_week < 1:
            raise ValueError("max_retention_week must be at least 1.")
        if len(self.variants) != 2:
            raise ValueError("Exactly two onboarding variants are required.")
        if len(self.variant_assignment) != len(self.variants):
            raise ValueError("variant_assignment must match variants.")
        if any(weight < 0 for weight in self.variant_assignment):
            raise ValueError("variant_assignment cannot contain negative weights.")
        if not isclose(sum(self.variant_assignment), 1.0, rel_tol=0.0, abs_tol=1e-9):
            raise ValueError("variant_assignment must sum to 1.0.")
        if not self.channels:
            raise ValueError("At least one acquisition channel is required.")


SEGMENT_PROFILES = {
    "consumer": {
        "share": 0.52,
        "activation_lift": -0.020,
        "retention_lift": -0.015,
        "arpu_multiplier": 0.78,
    },
    "small_business": {
        "share": 0.36,
        "activation_lift": 0.030,
        "retention_lift": 0.030,
        "arpu_multiplier": 1.15,
    },
    "enterprise": {
        "share": 0.12,
        "activation_lift": 0.045,
        "retention_lift": 0.065,
        "arpu_multiplier": 1.85,
    },
}
