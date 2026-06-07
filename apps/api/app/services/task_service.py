from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from app.config import OUTPUT_DIR
from app.services.parser_service import read_table
from app.tools.dataframe_tools import (
    add_calculated_amount,
    add_sequence,
    add_time_dimensions,
    convert_date_like_columns,
    convert_number_like_columns,
    dataframe_preview,
    filter_rows,
    group_summary,
    handle_missing_values,
    normalize_text_columns,
    remove_duplicates,
    split_phone_from_text,
    top_n,
)
from app.tools.analysis_tools import format_insight_text, generate_insights
from app.tools.export_tools import create_enhanced_workbook


def plan_task(prompt: str, schemas: list[dict[str, Any]]) -> dict[str, Any]:
    steps: list[dict[str, Any]] = []
    prompt_text = prompt.strip()

    if any(keyword in prompt_text for keyword in ["清洗", "标准化", "空格", "格式", "空值", "缺失"]):
        steps.append({"action": "clean_data", "label": "数据清洗与标准化"})
    if any(keyword in prompt_text for keyword in ["重复", "去重"]):
        steps.append({"action": "deduplicate", "label": "去除重复值"})
    if any(keyword in prompt_text for keyword in ["日期", "时间", "数值", "数字", "科学计数"]):
        steps.append({"action": "convert_types", "label": "转换日期/数值格式"})
    if any(keyword in prompt_text for keyword in ["拆分", "手机号", "姓名"]):
        steps.append({"action": "split_text", "label": "拆分文本列"})
    if any(keyword in prompt_text for keyword in ["筛选", "大于", "超过", "排序"]):
        steps.append({"action": "filter_sort", "label": "筛选与排序"})
    if any(keyword in prompt_text for keyword in ["求和", "计数", "统计", "汇总", "按", "透视"]):
        steps.append({"action": "aggregate", "label": "条件统计与汇总"})
    if any(keyword in prompt_text for keyword in ["top", "最高", "排名", "前"]):
        steps.append({"action": "top_n", "label": "Top N 排名"})
    if any(keyword in prompt_text for keyword in ["金额", "公式", "计算", "序号"]):
        steps.append({"action": "formula", "label": "公式批量应用"})
    if any(keyword in prompt_text for keyword in ["图", "可视化", "折线", "柱形", "饼图"]):
        steps.append({"action": "chart", "label": "图表制作与可视化"})

    if not steps:
        steps = [
            {"action": "clean_data", "label": "数据清洗与标准化"},
            {"action": "aggregate", "label": "自动汇总分析"},
            {"action": "chart", "label": "生成可视化图表"},
        ]

    return {
        "version": "0.1",
        "summary": f"根据需求执行：{prompt_text}",
        "steps": steps,
        "input_schema": schemas,
        "outputs": ["enhanced_excel", "preview", "summary"],
        "needs_confirmation": True,
    }


def execute_task(source_path: Path, prompt: str, plan: dict[str, Any], output_stem: str | None = None) -> dict[str, Any]:
    df = read_table(source_path)
    working_df = df.copy()
    result_df = pd.DataFrame()
    executed_steps: list[str] = []

    actions = [step["action"] for step in plan.get("steps", [])]
    working_df = add_time_dimensions(working_df, prompt)

    if "clean_data" in actions:
        working_df = normalize_text_columns(working_df)
        working_df = handle_missing_values(working_df)
        executed_steps.append("清洗文本和空行")

    if "deduplicate" in actions:
        working_df = remove_duplicates(working_df)
        executed_steps.append("去除重复数据")

    if "convert_types" in actions:
        working_df = convert_number_like_columns(working_df)
        working_df = convert_date_like_columns(working_df)
        executed_steps.append("转换日期和数值格式")

    if "split_text" in actions:
        working_df = split_phone_from_text(working_df)
        executed_steps.append("拆分文本列")

    if "formula" in actions:
        working_df = add_calculated_amount(working_df)
        if "序号" in prompt:
            working_df = add_sequence(working_df)
        executed_steps.append("应用计算列")

    if "filter_sort" in actions:
        working_df = filter_rows(working_df, prompt)
        executed_steps.append("筛选数据")

    if "aggregate" in actions:
        result_df = group_summary(working_df, prompt)
        executed_steps.append("生成汇总结果")

    if "top_n" in actions:
        result_df = top_n(working_df, prompt)
        executed_steps.append("生成 Top N 结果")

    if result_df.empty and ("chart" in actions or "aggregate" in actions):
        result_df = group_summary(working_df, prompt)

    insights = generate_insights(df, working_df, result_df, prompt)
    insight_text = format_insight_text(insights)

    safe_stem = output_stem or source_path.stem
    output_name = f"{safe_stem}_AI分析版.xlsx"
    output_path = OUTPUT_DIR / output_name
    create_enhanced_workbook(
        source_path=source_path,
        output_path=output_path,
        cleaned_df=working_df,
        result_df=result_df,
        summary={
            "prompt": prompt,
            "steps": executed_steps,
            "result_note": insight_text or "已生成增强版 Excel，包含 AI 分析摘要、清洗后数据、汇总数据和可视化图表。",
            "findings": insights.get("findings", []),
            "quality": insights.get("quality", []),
            "suggestions": insights.get("suggestions", []),
        },
    )

    return {
        "output_name": output_name,
        "output_path": str(output_path),
        "executed_steps": executed_steps,
        "preview": dataframe_preview(result_df if not result_df.empty else working_df),
        "row_count": int(len(working_df)),
        "result_row_count": int(len(result_df)) if not result_df.empty else 0,
        "insights": insights,
        "analysis_text": insight_text,
    }
