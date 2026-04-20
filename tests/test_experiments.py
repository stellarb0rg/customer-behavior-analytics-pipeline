from __future__ import annotations

import pandas as pd
import pytest

from customer_behavior_pipeline.experiments import (
    summarize_onboarding_experiment,
    two_proportion_z_test,
)
from customer_behavior_pipeline.pipeline import build_user_lifecycle


def test_two_proportion_z_test_calculates_lift_and_probability() -> None:
    result = two_proportion_z_test(
        control_successes=40,
        control_n=100,
        treatment_successes=55,
        treatment_n=100,
    )

    assert result["control_rate"] == 0.4
    assert result["treatment_rate"] == 0.55
    assert result["absolute_lift"] == pytest.approx(0.15)
    assert result["relative_lift"] == pytest.approx(0.375)
    assert result["z_score"] == pytest.approx(2.124, abs=0.001)
    assert result["p_value"] == pytest.approx(0.0337, abs=0.0001)


def test_two_proportion_z_test_rejects_impossible_counts() -> None:
    with pytest.raises(ValueError, match="control_successes"):
        two_proportion_z_test(control_successes=11, control_n=10, treatment_successes=5, treatment_n=10)


def test_experiment_summary_uses_control_and_guided_variants(
    sample_users: pd.DataFrame,
    sample_events: pd.DataFrame,
) -> None:
    lifecycle = build_user_lifecycle(sample_users, sample_events)
    experiment = summarize_onboarding_experiment(lifecycle).set_index("metric")

    activation = experiment.loc["activation"]

    assert activation["control_variant"] == "control_onboarding"
    assert activation["treatment_variant"] == "guided_onboarding"
    assert activation["control_users"] == 2
    assert activation["treatment_users"] == 1
    assert activation["control_rate"] == 0.5
    assert activation["treatment_rate"] == 1.0
    assert activation["absolute_lift"] == 0.5
