from __future__ import annotations

from pathlib import Path

import pandas as pd

from customer_behavior_pipeline.cli import run_pipeline
from customer_behavior_pipeline.config import SimulationConfig


def test_run_pipeline_writes_expected_outputs(tmp_path: Path) -> None:
    config = SimulationConfig(
        users=80,
        seed=9,
        output_dir=tmp_path / "outputs",
        raw_data_dir=tmp_path / "data" / "raw",
        processed_data_dir=tmp_path / "data" / "processed",
        report_dir=tmp_path / "reports",
    )

    result = run_pipeline(config)
    paths = result["paths"]

    assert isinstance(paths, dict)
    assert len(result["users"]) == 80
    assert len(result["events"]) > 80
    assert isinstance(result["lifecycle"], pd.DataFrame)

    expected_files = [
        "users",
        "events",
        "daily_event_index",
        "user_lifecycle",
        "cohort_retention",
        "funnel",
        "experiment",
        "channel_summary",
        "segment_summary",
        "metadata",
        "retention_plot",
        "funnel_plot",
        "channel_plot",
        "summary_report",
    ]
    for key in expected_files:
        assert paths[key].exists(), key

