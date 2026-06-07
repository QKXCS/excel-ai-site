from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def read_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    return pd.read_excel(path)


def infer_column_type(series: pd.Series) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "empty"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    if pd.api.types.is_numeric_dtype(series):
        return "number"

    sample = non_null.astype(str).head(20)
    parsed_dates = pd.to_datetime(sample, errors="coerce", format="mixed")
    if parsed_dates.notna().mean() >= 0.7:
        return "date_text"

    parsed_numbers = pd.to_numeric(sample.str.replace(",", "", regex=False), errors="coerce")
    if parsed_numbers.notna().mean() >= 0.7:
        return "number_text"

    return "text"


def parse_file_schema(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    df = read_table(path)
    columns = []
    for column in df.columns:
        series = df[column]
        columns.append(
            {
                "name": str(column),
                "type": infer_column_type(series),
                "missing_rate": round(float(series.isna().mean()), 4),
                "sample_values": [
                    "" if pd.isna(value) else str(value)
                    for value in series.dropna().head(5).tolist()
                ],
            }
        )

    schema = {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": columns,
    }
    preview = df.head(20).where(pd.notna(df), "").astype(str).to_dict(orient="records")
    return schema, preview
