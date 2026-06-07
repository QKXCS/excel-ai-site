from __future__ import annotations

import re
from typing import Any

import pandas as pd


def normalize_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for column in result.select_dtypes(include=["object"]).columns:
        result[column] = (
            result[column]
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
        result.loc[result[column].isin(["nan", "None"]), column] = ""
    return result


def remove_duplicates(df: pd.DataFrame, key_columns: list[str] | None = None) -> pd.DataFrame:
    if key_columns:
        existing = [column for column in key_columns if column in df.columns]
        if existing:
            return df.drop_duplicates(subset=existing, keep="first")
    return df.drop_duplicates(keep="first")


def handle_missing_values(df: pd.DataFrame, mode: str = "drop_empty_rows") -> pd.DataFrame:
    if mode == "fill_blank":
        return df.fillna("")
    return df.dropna(how="all")


def convert_number_like_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for column in result.columns:
        if result[column].dtype == "object":
            cleaned = result[column].astype(str).str.replace(",", "", regex=False)
            converted = pd.to_numeric(cleaned, errors="coerce")
            if converted.notna().mean() >= 0.7:
                result[column] = converted
    return result


def convert_date_like_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for column in result.columns:
        if result[column].dtype == "object" or "日期" in str(column) or "时间" in str(column):
            converted = pd.to_datetime(result[column], errors="coerce", format="mixed")
            if converted.notna().mean() >= 0.7:
                result[column] = converted.dt.strftime("%Y-%m-%d")
    return result


def split_phone_from_text(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    phone_pattern = re.compile(r"(1[3-9]\d{9})")
    for column in list(result.columns):
        if result[column].dtype != "object":
            continue
        sample = result[column].astype(str).head(50)
        if sample.str.contains(phone_pattern).mean() >= 0.2:
            phone_column = f"{column}_手机号"
            text_column = f"{column}_文本"
            result[phone_column] = result[column].astype(str).str.extract(phone_pattern, expand=False).fillna("")
            result[text_column] = result[column].astype(str).str.replace(phone_pattern, "", regex=True).str.strip()
            break
    return result


def best_group_columns(df: pd.DataFrame, prompt: str) -> list[str]:
    numeric_set = {str(column) for column in df.select_dtypes(include=["number"]).columns}
    columns = [str(column) for column in df.columns if str(column) not in numeric_set]
    matched = [column for column in columns if column in prompt]
    if matched:
        return matched[:3]

    preferred_keywords = ["部门", "地区", "月份", "月", "产品", "商品", "门店", "客户", "状态", "类目"]
    preferred = [
        column
        for column in columns
        if any(keyword in column for keyword in preferred_keywords)
    ]
    return preferred[:2]


def add_time_dimensions(df: pd.DataFrame, prompt: str) -> pd.DataFrame:
    result = df.copy()
    wants_month = any(keyword in prompt for keyword in ["月份", "按月", "月度", "趋势"])
    wants_date = any(keyword in prompt for keyword in ["日期", "时间", "趋势"])
    if not wants_month and not wants_date:
        return result

    date_candidates = [
        column
        for column in result.columns
        if "日期" in str(column) or "时间" in str(column) or "date" in str(column).lower()
    ]
    for column in date_candidates:
        parsed = pd.to_datetime(result[column], errors="coerce", format="mixed")
        if parsed.notna().mean() >= 0.5:
            if wants_month and "AI_月份" not in result.columns:
                result["AI_月份"] = parsed.dt.strftime("%Y-%m")
            if wants_date and "AI_日期" not in result.columns:
                result["AI_日期"] = parsed.dt.strftime("%Y-%m-%d")
            break
    return result


def best_numeric_columns(df: pd.DataFrame, prompt: str) -> list[str]:
    numeric_columns = [str(column) for column in df.select_dtypes(include=["number"]).columns]
    matched = [column for column in numeric_columns if column in prompt]
    if matched:
        return matched[:3]

    preferred_keywords = ["销售额", "金额", "费用", "数量", "薪资", "成本", "价格", "库存", "业绩"]
    preferred = [
        column
        for column in numeric_columns
        if any(keyword in column for keyword in preferred_keywords)
    ]
    return (preferred or numeric_columns)[:3]


def group_summary(df: pd.DataFrame, prompt: str) -> pd.DataFrame:
    group_columns = best_group_columns(df, prompt)
    numeric_columns = best_numeric_columns(df, prompt)
    if not group_columns or not numeric_columns:
        return pd.DataFrame()

    summary = (
        df.groupby(group_columns, dropna=False)[numeric_columns]
        .sum(numeric_only=True)
        .reset_index()
    )
    return summary


def top_n(df: pd.DataFrame, prompt: str, n: int = 10) -> pd.DataFrame:
    numeric_columns = best_numeric_columns(df, prompt)
    group_columns = best_group_columns(df, prompt)
    if not numeric_columns:
        return pd.DataFrame()
    if group_columns:
        summary = group_summary(df, prompt)
        if summary.empty:
            return pd.DataFrame()
        return summary.sort_values(numeric_columns[0], ascending=False).head(n)
    return df.sort_values(numeric_columns[0], ascending=False).head(n)


def filter_rows(df: pd.DataFrame, prompt: str) -> pd.DataFrame:
    result = df.copy()
    amount_match = re.search(r"(大于|超过|>)\s*(\d+(?:\.\d+)?)", prompt)
    if amount_match:
        threshold = float(amount_match.group(2))
        numeric_columns = best_numeric_columns(result, prompt)
        if numeric_columns:
            result = result[result[numeric_columns[0]] > threshold]
    return result


def add_calculated_amount(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    quantity_candidates = [column for column in result.columns if "数量" in str(column)]
    price_candidates = [column for column in result.columns if any(key in str(column) for key in ["单价", "价格"])]
    if quantity_candidates and price_candidates:
        quantity = pd.to_numeric(result[quantity_candidates[0]], errors="coerce").fillna(0)
        price = pd.to_numeric(result[price_candidates[0]], errors="coerce").fillna(0)
        result["AI_计算金额"] = quantity * price
    return result


def add_sequence(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result.insert(0, "AI_序号", range(1, len(result) + 1))
    return result


def dataframe_preview(df: pd.DataFrame, limit: int = 50) -> list[dict[str, Any]]:
    return df.head(limit).where(pd.notna(df), "").astype(str).to_dict(orient="records")
