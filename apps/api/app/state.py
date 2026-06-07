from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class FileRecord:
    id: str
    session_id: str
    original_name: str
    path: Path
    extension: str
    schema: dict[str, Any]
    preview: list[dict[str, Any]]


@dataclass
class TaskRecord:
    id: str
    session_id: str
    file_ids: list[str]
    prompt: str
    plan: dict[str, Any]
    status: str = "planned"
    outputs: dict[str, Any] = field(default_factory=dict)
    error_message: str | None = None


SESSIONS: dict[str, dict[str, Any]] = {}
FILES: dict[str, FileRecord] = {}
TASKS: dict[str, TaskRecord] = {}
