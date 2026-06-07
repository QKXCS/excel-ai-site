const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type UploadedFile = {
  file_id: string;
  original_name: string;
  schema: {
    row_count: number;
    column_count: number;
    columns: Array<{
      name: string;
      type: string;
      missing_rate: number;
      sample_values: string[];
    }>;
  };
  preview: Record<string, string>[];
};

export type TaskPlan = {
  task_id: string;
  plan: {
    summary: string;
    steps: Array<{ action: string; label: string }>;
    outputs: string[];
  };
};

export type ExecuteResult = {
  task_id: string;
  status: string;
  outputs: {
    output_name?: string;
    executed_steps?: string[];
    preview?: Record<string, string>[];
    row_count?: number;
    result_row_count?: number;
    analysis_text?: string;
    insights?: {
      findings?: string[];
      quality?: string[];
      suggestions?: string[];
    };
  };
  error_message?: string | null;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatResult = {
  reply: string;
  suggested_prompt: string;
  suggestions: string[];
  mode: string;
};

export async function createSession(): Promise<string> {
  const response = await fetch(`${API_BASE}/api/sessions`, { method: "POST" });
  if (!response.ok) throw new Error("创建匿名会话失败");
  const data = await response.json();
  return data.session_id;
}

export async function uploadFile(sessionId: string, file: File): Promise<UploadedFile> {
  const formData = new FormData();
  formData.append("session_id", sessionId);
  formData.append("file", file);
  const response = await fetch(`${API_BASE}/api/files/upload`, {
    method: "POST",
    body: formData
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail || "上传失败");
  }
  return response.json();
}

export async function createPlan(sessionId: string, fileIds: string[], prompt: string): Promise<TaskPlan> {
  const response = await fetch(`${API_BASE}/api/tasks/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, file_ids: fileIds, prompt })
  });
  if (!response.ok) throw new Error("生成执行计划失败");
  return response.json();
}

export async function executeTask(taskId: string): Promise<ExecuteResult> {
  const response = await fetch(`${API_BASE}/api/tasks/${taskId}/execute`, { method: "POST" });
  if (!response.ok) throw new Error("执行任务失败");
  return response.json();
}

export async function chatWithFile(
  sessionId: string,
  fileIds: string[],
  messages: ChatMessage[],
  question: string
): Promise<ChatResult> {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, file_ids: fileIds, messages, question })
  });
  if (!response.ok) throw new Error("智能对话失败");
  return response.json();
}

export function downloadUrl(taskId: string): string {
  return `${API_BASE}/api/tasks/${taskId}/download`;
}
