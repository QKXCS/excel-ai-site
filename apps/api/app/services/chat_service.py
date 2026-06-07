from __future__ import annotations

from typing import Any

from app.llm.provider import call_openai_response, has_openai_config
from app.state import FILES, TASKS


def _schema_summary(file_ids: list[str]) -> dict[str, Any]:
    files = [FILES[file_id] for file_id in file_ids if file_id in FILES]
    return {
        "files": [
            {
                "file_id": file.id,
                "name": file.original_name,
                "row_count": file.schema.get("row_count"),
                "column_count": file.schema.get("column_count"),
                "columns": file.schema.get("columns", []),
            }
            for file in files
        ]
    }


def _latest_task_context(session_id: str) -> dict[str, Any] | None:
    tasks = [task for task in TASKS.values() if task.session_id == session_id]
    if not tasks:
        return None
    task = tasks[-1]
    return {
        "prompt": task.prompt,
        "plan": task.plan,
        "status": task.status,
        "outputs": task.outputs,
        "error_message": task.error_message,
    }


def build_rule_based_reply(question: str, context: dict[str, Any]) -> tuple[str, str, list[str]]:
    files = context.get("schema", {}).get("files", [])
    latest_task = context.get("latest_task")
    columns = files[0].get("columns", []) if files else []
    column_names = [column["name"] for column in columns]
    numeric_columns = [column["name"] for column in columns if column.get("type") in {"number", "number_text"}]
    date_columns = [column["name"] for column in columns if "date" in column.get("type", "") or "日期" in column["name"] or "时间" in column["name"]]
    text_columns = [column["name"] for column in columns if column.get("type") == "text"]

    suggestions = []
    if text_columns and numeric_columns:
        suggestions.append(f"按{text_columns[0]}统计{numeric_columns[0]}，生成汇总表和图表")
    if date_columns and numeric_columns:
        suggestions.append(f"按月份分析{numeric_columns[0]}趋势，生成折线图")
    suggestions.append("清洗数据，去重，处理空值，导出增强版 Excel")

    lower = question.lower()
    if not files:
        return (
            "先上传一个 Excel 或 CSV 文件，我才能根据字段结构给你分析建议。上传后我会看字段、缺失率、重复情况，再帮你生成可执行需求。",
            "",
            suggestions,
        )

    if any(word in question for word in ["怎么分析", "分析什么", "建议", "不好", "结果"]):
        reply = [
            f"这个文件有 {files[0].get('row_count')} 行、{files[0].get('column_count')} 列。",
            f"我看到的字段包括：{'、'.join(column_names[:12])}。",
        ]
        if numeric_columns:
            reply.append(f"可作为指标的字段：{'、'.join(numeric_columns[:6])}。")
        if text_columns:
            reply.append(f"可作为维度的字段：{'、'.join(text_columns[:6])}。")
        if date_columns:
            reply.append(f"可做趋势分析的日期字段：{'、'.join(date_columns[:4])}。")
        if latest_task and latest_task.get("outputs", {}).get("analysis_text"):
            reply.append("上一次结果的关键发现我已经补充到结果区和增强版 Excel 的 AI_分析摘要里。")
        reply.append("建议先选一个维度和一个指标，例如“按部门统计销售额”或“按月份分析销售额趋势”。")
        return ("\n".join(reply), suggestions[0], suggestions)

    if any(word in question for word in ["清洗", "去重", "空值", "格式"]):
        prompt = "清洗数据，去重，处理空值，统一日期和数字格式，并导出增强版 Excel"
        return ("可以。这个需求会执行清洗、去重、格式转换，并在 Excel 里新增 AI_清洗后数据 和 AI_分析摘要。", prompt, suggestions)

    if any(word in question for word in ["图", "可视化", "趋势"]):
        metric = numeric_columns[0] if numeric_columns else "销售额"
        prompt = f"按月份分析{metric}趋势，生成图表，并导出增强版 Excel"
        return ("可以。为了让图表更有意义，我会优先找日期字段生成月份维度，再按指标做趋势图。", prompt, suggestions)

    if "xlookup" in lower or any(word in question for word in ["匹配", "查找", "关联"]):
        prompt = "根据关键字段跨表匹配数据，输出匹配结果、未匹配明细，并导出增强版 Excel"
        return ("可以做查找匹配。第一版会先识别共同字段，后续可以让你手动指定主键，避免误匹配。", prompt, suggestions)

    return (
        "我理解你的需求，但为了避免乱执行，建议你补充：按哪个字段分组、统计哪个指标、希望输出图表还是清洗后的表。",
        suggestions[0] if suggestions else "",
        suggestions,
    )


def chat(session_id: str, file_ids: list[str], messages: list[dict[str, str]], question: str) -> dict[str, Any]:
    context = {
        "schema": _schema_summary(file_ids),
        "latest_task": _latest_task_context(session_id),
    }
    llm_reply = call_openai_response(messages + [{"role": "user", "content": question}], context)
    reply, suggested_prompt, suggestions = build_rule_based_reply(question, context)
    if llm_reply:
        reply = llm_reply
    return {
        "reply": reply,
        "suggested_prompt": suggested_prompt,
        "suggestions": suggestions,
        "mode": "openai" if has_openai_config() and llm_reply else "local-rules",
    }
