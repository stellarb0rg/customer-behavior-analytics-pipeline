from __future__ import annotations

import pandas as pd
import pytest

from customer_behavior_pipeline.pipeline import build_daily_event_index
from customer_behavior_pipeline.validation import require_columns


def test_require_columns_reports_missing_fields() -> None:
    frame = pd.DataFrame({"user_id": ["u1"]})

    with pytest.raises(ValueError, match="events is missing required columns: event_id, timestamp"):
        require_columns(frame, ("user_id", "event_id", "timestamp"), "events")


def test_public_pipeline_functions_validate_input_shape() -> None:
    incomplete_events = pd.DataFrame({"user_id": ["u1"]})

    with pytest.raises(ValueError, match="events is missing required columns"):
        build_daily_event_index(incomplete_events)

