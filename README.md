# Gift Card Platform

Requires Python 3.10+, Node.js 20.19+ (20.x) or 22.12+, and pnpm.

## Backend

Run from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python -m uvicorn --app-dir backend/src main:create_app --factory --reload --host 127.0.0.1 --port 8000
```

[Backend API docs](http://127.0.0.1:8000/docs)

## Frontend

Keep the backend running. Open a second terminal at the repository root.

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open the URL Vite prints, usually [localhost:5173](http://localhost:5173).
