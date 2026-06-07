from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows


def write_dataframe(ws, df: pd.DataFrame) -> None:
    for row in dataframe_to_rows(df, index=False, header=True):
        ws.append(row)
    if ws.max_row >= 1:
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2F63C7")
    for column_cells in ws.columns:
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        ws.column_dimensions[get_column_letter(column_cells[0].column)].width = min(max_length + 2, 32)


def add_summary_sheet(wb, summary: dict[str, Any]) -> None:
    ws = wb.create_sheet("AI_分析摘要")
    ws.append(["项目", "内容"])
    ws.append(["用户需求", summary.get("prompt", "")])
    ws.append(["执行步骤", " -> ".join(summary.get("steps", []))])
    ws.append(["结果说明", summary.get("result_note", "")])
    for item in summary.get("findings", []):
        ws.append(["关键发现", item])
    for item in summary.get("quality", []):
        ws.append(["数据质量", item])
    for item in summary.get("suggestions", []):
        ws.append(["下一步建议", item])
    ws.append(["文件说明", "系统生成增强版 Excel，原始数据不被覆盖。"])
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F8F7A")
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 80


def add_chart_sheet(wb, result_df: pd.DataFrame) -> None:
    if result_df.empty:
        return
    numeric_columns = [
        index + 1
        for index, column in enumerate(result_df.columns)
        if pd.api.types.is_numeric_dtype(result_df[column])
    ]
    if not numeric_columns or len(result_df.columns) < 2:
        return

    ws = wb.create_sheet("AI_可视化图表")
    write_dataframe(ws, result_df.head(30))

    chart = LineChart() if result_df.shape[0] > 8 else BarChart()
    chart.title = "AI 数据可视化"
    chart.y_axis.title = str(result_df.columns[numeric_columns[0] - 1])
    chart.x_axis.title = str(result_df.columns[0])

    data = Reference(ws, min_col=numeric_columns[0], min_row=1, max_row=min(ws.max_row, 31))
    cats = Reference(ws, min_col=1, min_row=2, max_row=min(ws.max_row, 31))
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.height = 10
    chart.width = 18
    ws.add_chart(chart, "H2")


def create_enhanced_workbook(
    source_path: Path,
    output_path: Path,
    cleaned_df: pd.DataFrame,
    result_df: pd.DataFrame,
    summary: dict[str, Any],
) -> Path:
    if source_path.suffix.lower() == ".xlsx":
        wb = load_workbook(source_path)
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "原始数据"
        write_dataframe(ws, cleaned_df)

    add_summary_sheet(wb, summary)

    if not result_df.empty:
        ws_result = wb.create_sheet("AI_汇总数据")
        write_dataframe(ws_result, result_df)

    ws_cleaned = wb.create_sheet("AI_清洗后数据")
    write_dataframe(ws_cleaned, cleaned_df)
    add_chart_sheet(wb, result_df if not result_df.empty else cleaned_df)

    wb.save(output_path)
    return output_path
