from __future__ import annotations

from math import erfc, sqrt

import pandas as pd

from customer_behavior_pipeline.constants import EXPERIMENT_METRICS
from customer_behavior_pipeline.validation import require_columns


def summarize_onboarding_experiment(lifecycle: pd.DataFrame) -> pd.DataFrame:
    """Measure onboarding variant impact on activation and retention."""

    require_columns(
        lifecycle,
        ("onboarding_variant", *[column for _, column in EXPERIMENT_METRICS]),
        "lifecycle",
    )
    rows: list[dict[str, object]] = []
    variants = sorted(lifecycle["onboarding_variant"].unique())
    if len(variants) != 2:
        raise ValueError("Expected exactly two onboarding variants for the experiment summary.")

    control, treatment = variants[0], variants[1]
    control_df = lifecycle[lifecycle["onboarding_variant"] == control]
    treatment_df = lifecycle[lifecycle["onboarding_variant"] == treatment]

    for metric_name, column in EXPERIMENT_METRICS:
        control_successes = int(control_df[column].sum())
        treatment_successes = int(treatment_df[column].sum())
        control_n = len(control_df)
        treatment_n = len(treatment_df)
        test = two_proportion_z_test(
            control_successes,
            control_n,
            treatment_successes,
            treatment_n,
        )

        rows.append(
            {
                "metric": metric_name,
                "control_variant": control,
                "treatment_variant": treatment,
                "control_users": control_n,
                "treatment_users": treatment_n,
                "control_successes": control_successes,
                "treatment_successes": treatment_successes,
                "control_rate": round(test["control_rate"], 4),
                "treatment_rate": round(test["treatment_rate"], 4),
                "absolute_lift": round(test["absolute_lift"], 4),
                "relative_lift": round(test["relative_lift"], 4),
                "z_score": round(test["z_score"], 4),
                "p_value": round(test["p_value"], 6),
                "significant_at_95": test["p_value"] < 0.05,
            }
        )

    return pd.DataFrame(rows)


def two_proportion_z_test(
    control_successes: int,
    control_n: int,
    treatment_successes: int,
    treatment_n: int,
) -> dict[str, float]:
    """Run a two-sided z-test for two proportions."""

    if control_n <= 0 or treatment_n <= 0:
        raise ValueError("Both groups must contain at least one observation.")
    if not 0 <= control_successes <= control_n:
        raise ValueError("control_successes must be between 0 and control_n.")
    if not 0 <= treatment_successes <= treatment_n:
        raise ValueError("treatment_successes must be between 0 and treatment_n.")

    control_rate = control_successes / control_n
    treatment_rate = treatment_successes / treatment_n
    pooled_rate = (control_successes + treatment_successes) / (control_n + treatment_n)
    standard_error = sqrt(pooled_rate * (1 - pooled_rate) * (1 / control_n + 1 / treatment_n))

    if standard_error == 0:
        z_score = 0.0
        p_value = 1.0
    else:
        z_score = (treatment_rate - control_rate) / standard_error
        p_value = erfc(abs(z_score) / sqrt(2))

    relative_lift = (treatment_rate - control_rate) / control_rate if control_rate else 0.0

    return {
        "control_rate": control_rate,
        "treatment_rate": treatment_rate,
        "absolute_lift": treatment_rate - control_rate,
        "relative_lift": relative_lift,
        "z_score": z_score,
        "p_value": p_value,
    }
