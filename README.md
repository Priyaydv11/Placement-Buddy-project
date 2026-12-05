# Placement Buddy — Next.js + Django + MongoDB

Resume review and job-description matching app.

| Layer    | Technology                                   |
|----------|----------------------------------------------|
| Frontend | Next.js 15, React 19, TypeScript             |
| Backend  | **Python Django** (JSON API, JWT auth)       |
| Database | **MongoDB** (via PyMongo)                    |

## Features
- Register / login (hashed passwords, JWT)
- Upload PDF / DOCX / TXT resumes (8 MB max), text extracted and stored in MongoDB
- Rule-based resume analysis: skills, sections, word count, ATS issues, suggestions
- Job-description keyword match with matching / missing skills

## Requirements
- Python 3.10+
- Node.js 20.9+
- MongoDB 6+ (local, Docker, or Atlas)

## 1. Start MongoDB
Local service on `mongodb://localhost:27017`, **or** Docker:
```bash
docker compose up -d mongodb
```

## 2. Run the Django backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env  (a .env is already included)
python manage.py runserver 8000
```
Check: http://127.0.0.1:8000/health → `{"status":"ok","database":"connected"}`

Full end-to-end test (new terminal, backend running):
```bash
cd backend
python smoke_test.py        # prints PASS/FAIL for register, login, upload, analyze, match
```

No `migrate` is needed — MongoDB collections and indexes are created automatically.

## 3. Run the frontend
```bash
cd frontend
cp .env.local.example .env.local   # already included
npm install
npm run dev
```
Open http://localhost:3000, create an account, upload a resume, analyze it, and match it to a job description.

## Environment variables (`backend/.env`)
| Variable | Default | Purpose |
|---|---|---|
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection (use your Atlas URI if needed) |
| `DATABASE_NAME` | `placement_buddy` | Database name |
| `SECRET_KEY` | dev fallback | Django + JWT signing key — change it |
| `DEBUG` | `True` | Set `False` in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Django allowed hosts |
| `FRONTEND_ORIGIN` | `http://localhost:3000` | CORS origin |
| `UPLOAD_DIR` | `uploads` | Resume file storage |

`frontend/.env.local`: `NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api/v1`

## API routes (all under `/api/v1`)
- `POST /auth/register` · `POST /auth/login`
- `POST /resume/upload` (multipart field `file`)
- `GET /resume/my`
- `POST /resume/analyze/<resume_id>`
- `GET /resume/analysis/<analysis_id>`
- `POST /resume/match`

Resume routes need `Authorization: Bearer <token>`.

## MongoDB collections
`users`, `resumes`, `analyses` (created automatically, with indexes).

## Layout
```text
backend/
├── manage.py
├── config/      settings.py, urls.py, wsgi.py, asgi.py
├── api/         views_auth.py, views_resume.py, analyzer.py, parser.py, mongo.py, auth_utils.py, middleware.py
├── uploads/
└── requirements.txt
frontend/        Next.js app (unchanged API contract)
docker-compose.yml   MongoDB container
```

## Production notes
Set a long random `SECRET_KEY`, `DEBUG=False`, correct `ALLOWED_HOSTS` / `FRONTEND_ORIGIN`, run with `gunicorn config.wsgi`, use HTTPS, and persistent storage for `uploads/`.

## Troubleshooting
| Problem | Fix |
|---|---|
| `/health` shows 503 / "Cannot reach MongoDB" | Start MongoDB: `docker compose up -d mongodb` (or start your local service) and check `MONGODB_URI` |
| `ModuleNotFoundError` | Activate the venv, then `pip install -r requirements.txt` |
| Browser shows a CORS error | Frontend must run on `http://localhost:3000` (or set `FRONTEND_ORIGIN` in `backend/.env`) and restart the backend |
| Port 8000 already in use | `python manage.py runserver 8001` and set `NEXT_PUBLIC_API_URL=http://127.0.0.1:8001/api/v1` in `frontend/.env.local` |
| Atlas (`mongodb+srv://`) fails | Whitelist your IP in Atlas Network Access; `dnspython` is already in requirements |
