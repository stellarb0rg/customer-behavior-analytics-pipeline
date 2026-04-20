from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from customer_behavior_pipeline.analytics import (
    calculate_cohort_retention,
    calculate_funnel_dropoffs,
    summarize_acquisition_channels,
    summarize_segments,
)
from customer_behavior_pipeline.config import SimulationConfig
from customer_behavior_pipeline.experiments import summarize_onboarding_experiment
from customer_behavior_pipeline.pipeline import build_daily_event_index, build_user_lifecycle
from customer_behavior_pipeline.reporting import write_outputs
from customer_behavior_pipeline.simulation import simulate_event_stream

PipelineResult = dict[str, pd.DataFrame | dict[str, Path]]


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    result = run_pipeline(config_from_args(args))
    print_console_summary(result)


def config_from_args(args: argparse.Namespace) -> SimulationConfig:
    return SimulationConfig(
        users=args.users,
        start_date=args.start_date,
        sim_days=args.sim_days,
        signup_window_days=args.signup_window_days,
        seed=args.seed,
        max_retention_week=args.max_retention_week,
        output_dir=Path(args.output_dir),
        raw_data_dir=Path(args.raw_data_dir),
        processed_data_dir=Path(args.processed_data_dir),
        report_dir=Path(args.report_dir),
    )


def run_pipeline(config: SimulationConfig) -> PipelineResult:
    """Execute the full analytics workflow and return in-memory results."""

    users, events = simulate_event_stream(config)
    daily_event_index = build_daily_event_index(events)
    lifecycle = build_user_lifecycle(users, events)
    retention = calculate_cohort_retention(users, events, max_week=config.max_retention_week)
    funnel = calculate_funnel_dropoffs(lifecycle)
    experiment = summarize_onboarding_experiment(lifecycle)
    channel_summary = summarize_acquisition_channels(users, lifecycle, events)
    segment_summary = summarize_segments(lifecycle)

    paths = write_outputs(
        config=config,
        users=users,
        events=events,
        daily_event_index=daily_event_index,
        lifecycle=lifecycle,
        retention=retention,
        funnel=funnel,
        experiment=experiment,
        channel_summary=channel_summary,
        segment_summary=segment_summary,
    )

    return {
        "users": users,
        "events": events,
        "daily_event_index": daily_event_index,
        "lifecycle": lifecycle,
        "retention": retention,
        "funnel": funnel,
        "experiment": experiment,
        "channel_summary": channel_summary,
        "segment_summary": segment_summary,
        "paths": paths,
    }


def print_console_summary(result: PipelineResult) -> None:
    users = _frame(result, "users")
    events = _frame(result, "events")
    lifecycle = _frame(result, "lifecycle")
    experiment = _frame(result, "experiment")
    channel_summary = _frame(result, "channel_summary")
    paths = result["paths"]

    if not isinstance(paths, dict):
        raise TypeError("Pipeline result paths must be a dictionary.")

    activation_rate = lifecycle["activated"].mean()
    week_1_retention = lifecycle["retained_week_1"].mean()
    top_channel = channel_summary.iloc[0]
    activation_test = experiment[experiment["metric"] == "activation"].iloc[0]

    print("Customer behavior analytics pipeline complete")
    print(f"Users: {len(users):,}")
    print(f"Events: {len(events):,}")
    print(f"Activation rate: {activation_rate:.1%}")
    print(f"Week 1 retention: {week_1_retention:.1%}")
    print(
        "Guided onboarding activation lift: "
        f"{activation_test['absolute_lift']:.1%} "
        f"(p={activation_test['p_value']:.4f})"
    )
    print(
        "Best channel by LTV/cost: "
        f"{top_channel['channel']} ({top_channel['ltv_to_signup_cost']:.2f}x)"
    )
    print(f"Summary report: {paths['summary_report']}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the customer behavior analytics and experimentation pipeline."
    )
    parser.add_argument("--users", type=int, default=5_000, help="Number of users to simulate.")
    parser.add_argument("--start-date", default="2024-08-01", help="Simulation start date.")
    parser.add_argument("--sim-days", type=int, default=120, help="Observation window length.")
    parser.add_argument(
        "--signup-window-days",
        type=int,
        default=75,
        help="Number of days during which new users sign up.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible runs.")
    parser.add_argument(
        "--max-retention-week",
        type=int,
        default=8,
        help="Maximum weekly retention index to calculate.",
    )
    parser.add_argument("--output-dir", default="outputs", help="Directory for analysis CSV outputs.")
    parser.add_argument("--raw-data-dir", default="data/raw", help="Directory for generated raw data.")
    parser.add_argument(
        "--processed-data-dir",
        default="data/processed",
        help="Directory for processed lifecycle datasets.",
    )
    parser.add_argument("--report-dir", default="reports", help="Directory for charts and markdown report.")
    return parser.parse_args(argv)


def _frame(result: PipelineResult, key: str) -> pd.DataFrame:
    value = result[key]
    if not isinstance(value, pd.DataFrame):
        raise TypeError(f"Pipeline result {key!r} must be a DataFrame.")
    return value


if __name__ == "__main__":
    main()

