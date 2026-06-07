# Excel AI Site

Free MVP for natural-language Excel processing.

Current scope:

- Anonymous session, no login, no payment.
- Upload `.xlsx`, `.xls`, `.csv`.
- Parse schema and preview rows.
- Convert Chinese natural-language requests into a safe rule-based plan.
- Execute whitelisted data tools with pandas/openpyxl.
- Export an enhanced Excel workbook with original data, AI summary, result sheets, and charts.

## Project Structure

```text
apps/
  api/      FastAPI backend
  web/      Next.js frontend
```

## Run Backend

```powershell
cd apps/api
python -m uvicorn app.main:app --reload --port 8000
```

Or:

```powershell
cd apps/api
.\start-api.ps1
```

Backend docs:

```text
http://localhost:8000/docs
```

## Run Frontend

Install frontend dependencies first:

```powershell
cd apps/web
npm install
npm run dev
```

In the current sandbox, `npm install` may need user approval because it writes to the npm cache and downloads packages. The source code is already present.

Frontend:

```text
http://localhost:3000
```

## Quick Test Prompt

Use `samples/orders.csv`, then enter:

```text
帮我清洗数据，去重，按部门统计销售额，生成图表，并导出增强版 Excel
```

## Main API Flow

1. `POST /api/sessions`
2. `POST /api/files/upload`
3. `POST /api/tasks/plan`
4. `POST /api/tasks/{task_id}/execute`
5. `GET /api/tasks/{task_id}/download`

## Notes

- Files are saved under `apps/api/storage`.
- This MVP stores sessions, files, and tasks in memory.
- Production should replace in-memory storage with PostgreSQL and object storage.
- The backend never overwrites the uploaded file. It generates `*_AI分析版.xlsx`.
