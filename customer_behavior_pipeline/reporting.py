from __future__ import annotations

import json
import os
from pathlib import Path

_LOCAL_CACHE_DIR = (Path("outputs") / ".cache").resolve()
_LOCAL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("XDG_CACHE_HOME", str(_LOCAL_CACHE_DIR))
os.environ.setdefault("MPLCONFIGDIR", str((_LOCAL_CACHE_DIR / "matplotlib").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from customer_behavior_pipeline.config import SimulationConfig
from customer_behavior_pipeline.simulation import simulation_metadata


def write_outputs(
    *,
    config: SimulationConfig,
    users: pd.DataFrame,
    events: pd.DataFrame,
    daily_event_index: pd.DataFrame,
    lifecycle: pd.DataFrame,
    retention: pd.DataFrame,
    funnel: pd.DataFrame,
    experiment: pd.DataFrame,
    channel_summary: pd.DataFrame,
    segment_summary: pd.DataFrame,
) -> dict[str, Path]:
    """Persist datasets, analyses, plots, and a short executive report."""

    for directory in [
        config.raw_data_dir,
        config.processed_data_dir,
        config.output_dir,
        config.report_dir,
        Path(os.environ["MPLCONFIGDIR"]),
    ]:
        directory.mkdir(parents=True, exist_ok=True)

    paths = {
        "users": config.raw_data_dir / "users.csv",
        "events": config.raw_data_dir / "events.csv",
        "daily_event_index": config.processed_data_dir / "daily_event_index.csv",
        "user_lifecycle": config.processed_data_dir / "user_lifecycle.csv",
        "cohort_retention": config.output_dir / "cohort_retention.csv",
        "funnel": config.output_dir / "funnel_dropoffs.csv",
        "experiment": config.output_dir / "onboarding_ab_test.csv",
        "channel_summary": config.output_dir / "channel_unit_economics.csv",
        "segment_summary": config.output_dir / "segment_summary.csv",
        "metadata": config.output_dir / "simulation_metadata.json",
        "retention_plot": config.report_dir / "cohort_retention_heatmap.png",
        "funnel_plot": config.report_dir / "funnel_dropoffs.png",
        "channel_plot": config.report_dir / "channel_ltv_cac.png",
        "summary_report": config.report_dir / "executive_summary.md",
    }

    users.to_csv(paths["users"], index=False)
    events.to_csv(paths["events"], index=False)
    daily_event_index.to_csv(paths["daily_event_index"], index=False)
    lifecycle.to_csv(paths["user_lifecycle"], index=False)
    retention.to_csv(paths["cohort_retention"], index=False)
    funnel.to_csv(paths["funnel"], index=False)
    experiment.to_csv(paths["experiment"], index=False)
    channel_summary.to_csv(paths["channel_summary"], index=False)
    segment_summary.to_csv(paths["segment_summary"], index=False)
    paths["metadata"].write_text(json.dumps(simulation_metadata(config), indent=2), encoding="utf-8")

    _plot_retention_heatmap(retention, paths["retention_plot"])
    _plot_funnel(funnel, paths["funnel_plot"])
    _plot_channel_ltv_cac(channel_summary, paths["channel_plot"])
    _write_summary_report(
        paths["summary_report"],
        lifecycle,
        funnel,
        experiment,
        channel_summary,
        segment_summary,
        paths,
    )

    return paths


def _plot_retention_heatmap(retention: pd.DataFrame, path: Path) -> None:
    matrix = retention.pivot(index="cohort_week", columns="week_number", values="retention_rate").sort_index()
    fig, ax = plt.subplots(figsize=(10, max(4, 0.45 * len(matrix))))
    image = ax.imshow(matrix.values, aspect="auto", cmap="viridis", vmin=0, vmax=1)
    ax.set_title("Cohort Retention by Signup Week")
    ax.set_xlabel("Week Number")
    ax.set_ylabel("Signup Cohort")
    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(matrix.columns)
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)
    for y_index, cohort in enumerate(matrix.index):
        for x_index, week in enumerate(matrix.columns):
            ax.text(
                x_index,
                y_index,
                f"{matrix.loc[cohort, week]:.0%}",
                ha="center",
                va="center",
                color="white",
                fontsize=8,
            )
    fig.colorbar(image, ax=ax, label="Retention Rate")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _plot_funnel(funnel: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.bar(funnel["step"], funnel["users"], color="#2e7d6f")
    ax.set_title("Lifecycle Funnel Drop-Offs")
    ax.set_ylabel("Users")
    ax.tick_params(axis="x", labelrotation=25)
    for index, row in funnel.iterrows():
        ax.text(index, row["users"], f"{row['conversion_from_signup']:.0%}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _plot_channel_ltv_cac(channel_summary: pd.DataFrame, path: Path) -> None:
    ordered = channel_summary.sort_values("ltv_to_signup_cost", ascending=True)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(ordered["channel"], ordered["observed_ltv"], color="#3b82a0", label="Observed LTV")
    ax.barh(ordered["channel"], ordered["cost_per_signup"], color="#d66a5d", alpha=0.75, label="Cost per signup")
    ax.set_title("Channel LTV vs. Acquisition Cost")
    ax.set_xlabel("Dollars per user")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _write_summary_report(
    path: Path,
    lifecycle: pd.DataFrame,
    funnel: pd.DataFrame,
    experiment: pd.DataFrame,
    channel_summary: pd.DataFrame,
    segment_summary: pd.DataFrame,
    paths: dict[str, Path],
) -> None:
    activation_rate = lifecycle["activated"].mean()
    week_1_retention = lifecycle["retained_week_1"].mean()
    paid_conversion = lifecycle["became_paid"].mean()
    observed_ltv = lifecycle["total_revenue"].mean()
    top_channel = channel_summary.iloc[0]
    activation_test = experiment[experiment["metric"] == "activation"].iloc[0]
    biggest_dropoff = funnel.iloc[1:].sort_values("dropoff_from_previous", ascending=False).iloc[0]
    top_segment = segment_summary.iloc[0]
    dropoff_step = biggest_dropoff["step"]
    dropoff_rate = biggest_dropoff["dropoff_from_previous"]
    activation_lift = activation_test["absolute_lift"]
    activation_p_value = activation_test["p_value"]
    top_channel_name = top_channel["channel"]
    top_channel_ltv = top_channel["observed_ltv"]
    top_channel_cost = top_channel["cost_per_signup"]
    top_channel_ratio = top_channel["ltv_to_signup_cost"]
    top_segment_name = top_segment["segment"]
    top_segment_ltv = top_segment["observed_ltv"]

    report_lines = [
        "# Executive Summary",
        "",
        "## Overall Performance",
        "",
        f"- Users simulated: {len(lifecycle):,}",
        f"- Activation rate: {activation_rate:.1%}",
        f"- Week 1 retention: {week_1_retention:.1%}",
        f"- Paid conversion: {paid_conversion:.1%}",
        f"- Observed LTV: ${observed_ltv:.2f}",
        "",
        "## Funnel Drop-Off",
        "",
        (
            f"The largest relative drop-off happened at `{dropoff_step}`, where "
            f"{dropoff_rate:.1%} of users failed to progress from the previous step."
        ),
        "",
        "## Onboarding Experiment",
        "",
        (
            f"The guided onboarding treatment changed activation by {activation_lift:.1%} "
            f"versus control with p-value {activation_p_value:.4f}."
        ),
        "",
        "## Acquisition Quality",
        "",
        (
            f"Best LTV-to-cost channel: `{top_channel_name}` with observed LTV "
            f"${top_channel_ltv:.2f}, signup cost ${top_channel_cost:.2f}, "
            f"and LTV/cost ratio {top_channel_ratio:.2f}."
        ),
        "",
        f"Best segment by observed LTV: `{top_segment_name}` at ${top_segment_ltv:.2f} per user.",
        "",
        "## Output Files",
        "",
        f"- Raw users: `{paths['users']}`",
        f"- Raw events: `{paths['events']}`",
        f"- Daily event index: `{paths['daily_event_index']}`",
        f"- User lifecycle table: `{paths['user_lifecycle']}`",
        f"- Cohort retention: `{paths['cohort_retention']}`",
        f"- Funnel drop-offs: `{paths['funnel']}`",
        f"- Onboarding A/B test: `{paths['experiment']}`",
        f"- Channel unit economics: `{paths['channel_summary']}`",
        f"- Retention heatmap: `{paths['retention_plot']}`",
        f"- Funnel plot: `{paths['funnel_plot']}`",
        f"- Channel LTV/CAC plot: `{paths['channel_plot']}`",
    ]
    path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
