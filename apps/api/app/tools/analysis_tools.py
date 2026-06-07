from __future__ import annotations

from typing import Any

import pandas as pd


def profile_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    missing_rates = {
        str(column): round(float(df[column].isna().mean()), 4)
        for column in df.columns
    }
    numeric_columns = [str(column) for column in df.select_dtypes(include=["number"]).columns]
    text_columns = [str(column) for column in df.select_dtypes(include=["object"]).columns]

    numeric_stats: dict[str, Any] = {}
    for column in numeric_columns[:8]:
        series = df[column].dropna()
        if series.empty:
            continue
        numeric_stats[column] = {
            "sum": round(float(series.sum()), 2),
            "mean": round(float(series.mean()), 2),
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
        }

    high_missing = [
        column for column, rate in missing_rates.items()
        if rate >= 0.2
    ]

    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_rates": missing_rates,
        "high_missing_columns": high_missing,
        "numeric_columns": numeric_columns,
        "text_columns": text_columns,
        "numeric_stats": numeric_stats,
    }


def generate_insights(
    original_df: pd.DataFrame,
    cleaned_df: pd.DataFrame,
    result_df: pd.DataFrame,
    prompt: str,
) -> dict[str, Any]:
    original_profile = profile_dataframe(original_df)
    cleaned_profile = profile_dataframe(cleaned_df)
    findings: list[str] = []
    quality: list[str] = []
    suggestions: list[str] = []

    removed_rows = original_profile["row_count"] - cleaned_profile["row_count"]
    if removed_rows > 0:
        findings.append(f"清洗后减少 {removed_rows} 行，主要来自空行或重复行处理。")
    else:
        findings.append("清洗后行数未减少，说明没有删除整行数据。")

    if original_profile["duplicate_rows"] > 0:
        quality.append(f"原始数据存在 {original_profile['duplicate_rows']} 行完全重复记录，建议确认是否为重复订单或重复客户。")

    if original_profile["high_missing_columns"]:
        quality.append(
            "以下字段缺失率较高，分析前建议确认业务含义："
            + "、".join(original_profile["high_missing_columns"][:5])
        )

    for column, stats in cleaned_profile["numeric_stats"].items():
        findings.append(
            f"{column} 合计 {stats['sum']}，平均 {stats['mean']}，范围 {stats['min']} - {stats['max']}。"
        )

    if not result_df.empty:
        numeric_columns = [column for column in result_df.columns if pd.api.types.is_numeric_dtype(result_df[column])]
        if numeric_columns and len(result_df.columns) >= 2:
            metric = numeric_columns[0]
            sorted_df = result_df.sort_values(metric, ascending=False).head(3)
            leaders = []
            for _, row in sorted_df.iterrows():
                dimension = " / ".join(str(row[column]) for column in result_df.columns if column != metric)[:80]
                leaders.append(f"{dimension}: {row[metric]}")
            findings.append(f"汇总结果中，{metric} 排名前三为：" + "；".join(leaders))

    if "月份" not in prompt and any("日期" in str(column) or "时间" in str(column) for column in cleaned_df.columns):
        suggestions.append("可以继续按月份做趋势分析，观察是否存在季节性变化。")
    if cleaned_profile["numeric_columns"] and cleaned_profile["text_columns"]:
        suggestions.append("可以选择一个文本维度和一个数值指标做分组汇总，例如按部门统计销售额。")
    if original_profile["duplicate_rows"] > 0:
        suggestions.append("可以把重复记录单独导出为异常明细，方便人工核对。")
    suggestions.append("可以把当前处理流程保存成模板，下次上传同格式文件直接复用。")

    return {
        "findings": findings[:8],
        "quality": quality[:6],
        "suggestions": suggestions[:6],
        "profile": cleaned_profile,
    }


def format_insight_text(insights: dict[str, Any]) -> str:
    parts = []
    if insights.get("findings"):
        parts.append("关键发现：\n" + "\n".join(f"- {item}" for item in insights["findings"]))
    if insights.get("quality"):
        parts.append("数据质量：\n" + "\n".join(f"- {item}" for item in insights["quality"]))
    if insights.get("suggestions"):
        parts.append("下一步建议：\n" + "\n".join(f"- {item}" for item in insights["suggestions"]))
    return "\n\n".join(parts)
