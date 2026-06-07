from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_BYTES, UPLOAD_DIR, ensure_storage_dirs
from app.schemas import ChatRequest, ChatResponse, ExecuteResponse, FileResponse as FileResponseModel, PlanRequest, PlanResponse, SessionResponse
from app.services.chat_service import chat
from app.services.parser_service import parse_file_schema
from app.services.task_service import execute_task, plan_task
from app.state import FILES, SESSIONS, TASKS, FileRecord, TaskRecord

ensure_storage_dirs()

app = FastAPI(title="Excel AI Site API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/sessions", response_model=SessionResponse)
def create_session() -> SessionResponse:
    session_id = str(uuid.uuid4())
    now = datetime.utcnow()
    SESSIONS[session_id] = {
        "created_at": now.isoformat(),
        "last_seen_at": now.isoformat(),
        "expires_at": (now + timedelta(days=7)).isoformat(),
    }
    return SessionResponse(session_id=session_id)


@app.post("/api/files/upload", response_model=FileResponseModel)
async def upload_file(session_id: str = Form(...), file: UploadFile = File(...)) -> FileResponseModel:
    suffix = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持 .xlsx、.xls、.csv 文件")

    file_id = str(uuid.uuid4())
    saved_path = UPLOAD_DIR / f"{file_id}{suffix}"
    size = 0
    with saved_path.open("wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_FILE_SIZE_BYTES:
                saved_path.unlink(missing_ok=True)
                raise HTTPException(status_code=400, detail="文件超过 20MB 免费版限制")
            buffer.write(chunk)

    try:
        schema, preview = parse_file_schema(saved_path)
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"文件解析失败：{exc}") from exc

    record = FileRecord(
        id=file_id,
        session_id=session_id,
        original_name=file.filename,
        path=saved_path,
        extension=suffix,
        schema=schema,
        preview=preview,
    )
    FILES[file_id] = record
    return FileResponseModel(
        file_id=file_id,
        original_name=file.filename,
        schema=schema,
        preview=preview,
    )


@app.post("/api/tasks/plan", response_model=PlanResponse)
def create_plan(request: PlanRequest) -> PlanResponse:
    file_records = [FILES[file_id] for file_id in request.file_ids if file_id in FILES]
    if not file_records:
        raise HTTPException(status_code=404, detail="未找到上传文件")

    schemas = [record.schema for record in file_records]
    plan = plan_task(request.prompt, schemas)
    task_id = str(uuid.uuid4())
    TASKS[task_id] = TaskRecord(
        id=task_id,
        session_id=request.session_id,
        file_ids=request.file_ids,
        prompt=request.prompt,
        plan=plan,
    )
    return PlanResponse(task_id=task_id, plan=plan)


@app.post("/api/tasks/{task_id}/execute", response_model=ExecuteResponse)
def execute(task_id: str) -> ExecuteResponse:
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    file_record = FILES.get(task.file_ids[0])
    if not file_record:
        raise HTTPException(status_code=404, detail="文件不存在")

    task.status = "running"
    try:
        outputs = execute_task(file_record.path, task.prompt, task.plan, output_stem=Path(file_record.original_name).stem)
        task.status = "finished"
        task.outputs = outputs
    except Exception as exc:
        task.status = "failed"
        task.error_message = str(exc)

    return ExecuteResponse(
        task_id=task.id,
        status=task.status,
        outputs=task.outputs,
        error_message=task.error_message,
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat_with_file(request: ChatRequest) -> ChatResponse:
    result = chat(
        session_id=request.session_id,
        file_ids=request.file_ids,
        messages=[message.model_dump() for message in request.messages],
        question=request.question,
    )
    return ChatResponse(**result)


@app.get("/api/tasks/{task_id}/download")
def download_task_output(task_id: str) -> FileResponse:
    task = TASKS.get(task_id)
    if not task or not task.outputs.get("output_path"):
        raise HTTPException(status_code=404, detail="输出文件不存在")
    output_path = task.outputs["output_path"]
    return FileResponse(
        output_path,
        filename=task.outputs.get("output_name", "AI分析版.xlsx"),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.delete("/api/dev/clear")
def clear_dev_storage() -> dict[str, str]:
    FILES.clear()
    TASKS.clear()
    for directory in [UPLOAD_DIR, UPLOAD_DIR.parent / "outputs"]:
        if directory.exists():
            shutil.rmtree(directory)
            directory.mkdir(parents=True, exist_ok=True)
    return {"status": "cleared"}
