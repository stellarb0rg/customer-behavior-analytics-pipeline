from __future__ import annotations

from collections.abc import Iterable

import pandas as pd


def require_columns(frame: pd.DataFrame, required: Iterable[str], frame_name: str) -> None:
    """Fail early when a public pipeline function receives the wrong shape."""

    missing = sorted(set(required).difference(frame.columns))
    if missing:
        missing_columns = ", ".join(missing)
        raise ValueError(f"{frame_name} is missing required columns: {missing_columns}")

