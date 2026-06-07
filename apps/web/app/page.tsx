"use client";

import { useEffect, useMemo, useState } from "react";
import { BarChart3, Download, FileSpreadsheet, MessageSquare, Play, Sparkles, Upload } from "lucide-react";
import { chatWithFile, createPlan, createSession, downloadUrl, executeTask, uploadFile, type ChatMessage, type ExecuteResult, type TaskPlan, type UploadedFile } from "../lib/api";

const examples = [
  "帮我清洗数据，去重、处理空值、统一日期和数字格式，然后生成增强版 Excel",
  "按部门统计销售额，生成汇总表和柱形图",
  "筛选业绩大于 100000 的销售部员工，并导出结果",
  "给订单表新增订单金额列，等于数量乘以单价",
  "做销售趋势可视化，并把图表加到 Excel 里面"
];

export default function HomePage() {
  const [sessionId, setSessionId] = useState("");
  const [file, setFile] = useState<UploadedFile | null>(null);
  const [prompt, setPrompt] = useState(examples[0]);
  const [plan, setPlan] = useState<TaskPlan | null>(null);
  const [result, setResult] = useState<ExecuteResult | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content: "上传文件后可以直接问我：这个表适合怎么分析？为什么结果不好？应该按哪个字段统计？"
    }
  ]);
  const [question, setQuestion] = useState("这个表适合怎么分析？");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const existing = window.localStorage.getItem("excel_ai_session_id");
    if (existing) {
      setSessionId(existing);
      return;
    }
    createSession()
      .then((id) => {
        window.localStorage.setItem("excel_ai_session_id", id);
        setSessionId(id);
      })
      .catch((err) => setError(err.message));
  }, []);

  const previewColumns = useMemo(() => {
    if (!file?.preview.length) return [];
    return Object.keys(file.preview[0]);
  }, [file]);

  async function onUpload(selected: File | null) {
    if (!selected || !sessionId) return;
    setBusy("upload");
    setError("");
    setPlan(null);
    setResult(null);
    try {
      const uploaded = await uploadFile(sessionId, selected);
      setFile(uploaded);
    } catch (err) {
      setError(err instanceof Error ? err.message : "上传失败");
    } finally {
      setBusy("");
    }
  }

  async function onPlan() {
    if (!file || !prompt.trim()) return;
    setBusy("plan");
    setError("");
    setResult(null);
    try {
      const nextPlan = await createPlan(sessionId, [file.file_id], prompt);
      setPlan(nextPlan);
    } catch (err) {
      setError(err instanceof Error ? err.message : "生成计划失败");
    } finally {
      setBusy("");
    }
  }

  async function onExecute() {
    if (!plan) return;
    setBusy("execute");
    setError("");
    try {
      const nextResult = await executeTask(plan.task_id);
      setResult(nextResult);
      if (nextResult.error_message) setError(nextResult.error_message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "执行失败");
    } finally {
      setBusy("");
    }
  }

  async function onChat() {
    if (!question.trim()) return;
    const nextMessages: ChatMessage[] = [...messages, { role: "user", content: question }];
    setMessages(nextMessages);
    setQuestion("");
    setBusy("chat");
    setError("");
    try {
      const response = await chatWithFile(
        sessionId,
        file ? [file.file_id] : [],
        messages,
        question
      );
      setMessages([...nextMessages, { role: "assistant", content: `${response.reply}\n\n模式：${response.mode}` }]);
      if (response.suggested_prompt) {
        setPrompt(response.suggested_prompt);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "智能对话失败");
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-mark">表</div>
            <div>
              <h1>AI Excel 免费处理工具</h1>
              <p>上传文件，用中文完成清洗、汇总、可视化和增强版 Excel 导出</p>
            </div>
          </div>
          <span className="pill">免费 MVP · 匿名使用 · 不接支付</span>
        </div>
      </header>

      <main className="main">
        <section className="panel left">
          <h2>上传与需求</h2>
          <div className="upload">
            <label htmlFor="file">Excel / CSV 文件</label>
            <input
              id="file"
              type="file"
              accept=".xlsx,.xls,.csv"
              onChange={(event) => onUpload(event.target.files?.[0] || null)}
            />
            <p className="muted">免费版单文件 20MB 内，当前不需要登录。</p>
          </div>

          <label htmlFor="prompt">自然语言需求</label>
          <textarea id="prompt" value={prompt} onChange={(event) => setPrompt(event.target.value)} />

          <div className="examples">
            {examples.map((item) => (
              <button key={item} type="button" onClick={() => setPrompt(item)}>
                {item.slice(0, 18)}
              </button>
            ))}
          </div>

          <div className="button-row">
            <button className="button" disabled={!file || !!busy} onClick={onPlan}>
              <Sparkles size={17} /> 生成计划
            </button>
            <button className="button secondary" disabled={!plan || !!busy} onClick={onExecute}>
              <Play size={17} /> 执行处理
            </button>
          </div>

          {busy && <p className="muted">正在处理：{busy}</p>}
          {error && <p className="error">{error}</p>}
        </section>

        <section className="panel right">
          <h2>工作台</h2>
          <div className="grid">
            <article className="card">
              <div className="card-head">
                <strong><FileSpreadsheet size={16} /> 文件结构</strong>
                {file && <span className="muted">{file.original_name}</span>}
              </div>
              <div className="card-body">
                {!file ? (
                  <p className="muted">上传文件后会显示字段类型、缺失率和预览数据。</p>
                ) : (
                  <>
                    <p className="muted">{file.schema.row_count} 行 · {file.schema.column_count} 列</p>
                    <div className="schema">
                      {file.schema.columns.map((column) => (
                        <div className="field" key={column.name}>
                          <strong>{column.name}</strong>
                          <span>{column.type} · 缺失率 {Math.round(column.missing_rate * 100)}%</span>
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            </article>

            <article className="card">
              <div className="card-head"><strong><MessageSquare size={16} /> 智能对话</strong></div>
              <div className="card-body chat">
                <div className="messages">
                  {messages.map((message, index) => (
                    <div className={`message ${message.role}`} key={`${message.role}-${index}`}>
                      {message.content}
                    </div>
                  ))}
                </div>
                <div className="chat-input">
                  <input
                    value={question}
                    placeholder="问：为什么结果不好？该怎么分析？"
                    onChange={(event) => setQuestion(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter") onChat();
                    }}
                  />
                  <button className="button secondary" disabled={busy === "chat"} onClick={onChat}>
                    提问
                  </button>
                </div>
                <div className="examples">
                  {[
                    "这个表适合怎么分析？",
                    "为什么结果不好？",
                    "帮我生成更明确的需求"
                  ].map((item) => (
                    <button key={item} type="button" onClick={() => setQuestion(item)}>
                      {item}
                    </button>
                  ))}
                </div>
              </div>
            </article>

            <article className="card">
              <div className="card-head"><strong><Sparkles size={16} /> 执行计划</strong></div>
              <div className="card-body">
                {!plan ? (
                  <p className="muted">点击“生成计划”后，这里会列出系统准备执行的白名单步骤。</p>
                ) : (
                  <>
                    <p>{plan.plan.summary}</p>
                    <ol className="steps">
                      {plan.plan.steps.map((step) => (
                        <li key={step.action}>{step.label}</li>
                      ))}
                    </ol>
                  </>
                )}
              </div>
            </article>

            <article className="card">
              <div className="card-head">
                <strong><BarChart3 size={16} /> 结果预览</strong>
                {result?.status === "finished" && plan && (
                  <a className="button secondary" href={downloadUrl(plan.task_id)}>
                    <Download size={16} /> 下载增强版 Excel
                  </a>
                )}
              </div>
              <div className="card-body">
                {!result ? (
                  <p className="muted">执行后会展示预览，并生成包含 AI 分析工作表的 Excel。</p>
                ) : (
                  <>
                    <p className="muted">
                      状态：{result.status} · 处理后 {result.outputs.row_count || 0} 行
                      {result.outputs.result_row_count ? ` · 结果 ${result.outputs.result_row_count} 行` : ""}
                    </p>
                    {result.outputs.executed_steps?.length ? (
                      <ol className="steps">
                        {result.outputs.executed_steps.map((step) => <li key={step}>{step}</li>)}
                      </ol>
                    ) : null}
                    {result.outputs.analysis_text ? (
                      <div className="analysis-text">{result.outputs.analysis_text}</div>
                    ) : null}
                    <PreviewTable rows={result.outputs.preview || []} />
                  </>
                )}
              </div>
            </article>

            <article className="card">
              <div className="card-head"><strong><Upload size={16} /> 文件预览</strong></div>
              <div className="card-body">
                <PreviewTable rows={file?.preview || []} columns={previewColumns} />
              </div>
            </article>
          </div>
        </section>
      </main>
    </div>
  );
}

function PreviewTable({ rows, columns }: { rows: Record<string, string>[]; columns?: string[] }) {
  const cols = columns?.length ? columns : rows.length ? Object.keys(rows[0]) : [];
  if (!rows.length || !cols.length) return <p className="muted">暂无数据。</p>;
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>{cols.map((column) => <th key={column}>{column}</th>)}</tr>
        </thead>
        <tbody>
          {rows.slice(0, 20).map((row, index) => (
            <tr key={index}>
              {cols.map((column) => <td key={column}>{row[column]}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
