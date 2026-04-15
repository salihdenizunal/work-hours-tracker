# Working Hours Tracker

A fullstack working hours tracking application with time entry management, overtime calculation, and leave tracking.

## Application Status

### ✅ Completed Features
- **User Authentication**: JWT-based login/signup with secure password hashing
- **Time Tracking**: Entry/exit logging with hourly work calculations
- **Leave Management**: 
  - Medical reports (full-day)
  - Annual leave tracking (full-day)
  - Hourly personal leave with flexible intervals
- **Smart Validations**: 
  - Medical and annual leave are mutually exclusive with time records
  - Personal leave intervals cannot overlap
  - Automatic overtime and daily balance calculations
- **UI/UX**:
  - Responsive React dashboard with TypeScript
  - Real-time auth redirects (recently fixed: no more dashboard flash on auth check)
  - Date-based record filtering
  - Daily and monthly summary views

### 📊 Database Models
- **User**: username, password_hash
- **Record**: datetime, type (entry/exit), user_id
- **MedicalReport**: day, user_id
- **AnnualLeave**: day, user_id
- **PersonalLeave**: day, start_time, end_time, user_id

## Stack

- **Backend**: FastAPI + SQLAlchemy + JWT auth
- **Frontend**: Next.js (React + TypeScript)
- **Local DB**: SQLite
- **Production DB**: PostgreSQL (Neon/Supabase-ready via DATABASE_URL env var)
- **Containerization**: Docker + Docker Compose

## Project Structure

```
backend/
  app/
    main.py              # FastAPI app, routes init
    models.py            # SQLAlchemy ORM models
    schemas.py           # Pydantic request/response schemas
    database.py          # DB session, Base class
    auth.py              # JWT utilities, password hashing
    routes/
      auth.py            # Login, signup endpoints
      records.py         # Time entry CRUD
      annual_leaves.py   # Annual leave CRUD
      medical_reports.py # Medical leave CRUD
      personal_leaves.py # Hourly personal leave CRUD
      summary.py         # Daily/monthly summary calculations
    services/
      calculator.py      # Work hours, overtime calculations
      time_utils.py      # Date/time utilities

frontend/
  app/
    layout.tsx           # Root layout
    page.tsx             # Home (auth redirect)
    login/page.tsx       # Login form
    signup/page.tsx      # Registration form
    dashboard/page.tsx   # Main app (protected)
  components/
    AuthProvider.tsx     # Auth check wrapper (prevents render flashing)
    DailySummary.tsx     # Daily stats view
    MonthlySummary.tsx   # Monthly stats view
    ExitSuggestion.tsx   # Recommended exit time
    RecordForm.tsx       # Time entry form
  lib/
    api.ts               # Backend API calls
    auth.ts              # Token storage/retrieval
  types/
    index.ts             # TypeScript interfaces
```

## Local Environment Status

### Currently Running (Docker)
When `docker compose up --build` is executed:

```
✅ PostgreSQL (working-hours-db): localhost:5432
   - Database: working_hours
   - User: postgres / Password: postgres
   - Volume: postgres_data (persistent storage)
   - Health check: pg_isready (10 retries, 5s intervals)

✅ FastAPI Backend (working-hours-backend): localhost:8000
   - Hot reload enabled (detects code changes)
   - Depends on: Database (waits for health check)
   - Environment:
     * DATABASE_URL: postgresql+psycopg2://postgres:postgres@db:5432/working_hours
     * JWT_SECRET: change-me-in-production
     * ACCESS_TOKEN_EXPIRE_MINUTES: 120

✅ Next.js Frontend (working-hours-frontend): localhost:3000
   - Dev server with hot module reloading
   - Depends on: Backend (waits for startup)
   - Volumes:
     * /app (app code)
     * /app/node_modules (persistent)
     * /app/.next (persistent build cache)
   - Environment: NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

### Development Workflow
1. **Start all services**: `docker compose up --build` (or `docker compose up` if already built)
2. **View logs**: `docker compose logs -f [service-name]` (backend, frontend, db)
3. **Access services**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000 / http://localhost:8000/docs (Swagger UI)
   - Database: localhost:5432 (psql or client tool)
4. **Hot reload**: Changes to backend/frontend code automatically reload in containers
5. **Stop services**: `docker compose down` (keeps data in postgres_data volume)
6. **Rebuild after dependency changes**: `docker compose up --build`

## Manual Setup (Optional - for local development without Docker)

### Backend Setup

1. Create virtual environment and install dependencies:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

2. Set up SQLite database (or use PostgreSQL):

```bash
# SQLite (default)
# No setup needed, file is created automatically

# PostgreSQL (optional)
export DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/working_hours
```

3. Run backend:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend available at http://localhost:8000, docs at http://localhost:8000/docs

### Frontend Setup

1. Install dependencies:

```bash
cd frontend
npm install
```

2. Create `.env.local`:

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

3. Run frontend:

```bash
npm run dev
```

Frontend available at http://localhost:3000

Stop and remove DB volume:

```bash
docker compose down -v
```

## API Endpoints

- POST /auth/signup
- POST /auth/login
- POST /records
- GET /records?date=YYYY-MM-DD
- GET /records/month?month=YYYY-MM
- GET /summary/daily?date=YYYY-MM-DD
- GET /summary/monthly?month=YYYY-MM
- GET /suggest-exit?date=YYYY-MM-DD
- POST /medical-reports
- GET /medical-reports?month=YYYY-MM
- DELETE /medical-reports?day=YYYY-MM-DD
- POST /personal-leaves
- GET /personal-leaves?month=YYYY-MM
- PUT /personal-leaves/{leave_id}
- DELETE /personal-leaves/{leave_id}

## Business Rules Implemented

- Working window clamped to 07:00-21:00
- Policy change effective date: 13.04.2026
- Weekdays:
  - Before 13.04.2026: required 8.5h
  - From 13.04.2026: required 8.0h
  - Lunch (12:00-13:00) deducted if overlapped
- Saturdays:
  - No required hours
  - No lunch deduction
  - All work contributes to overtime
  - From 13.04.2026: max 8 paid hours
- Max paid hours (non-Sunday):
  - Weekdays: 11h
  - Saturday: 8h from 13.04.2026
- Sundays ignored (0 worked, 0 expected)
- All record types are blocked on Sundays (entry/exit, medical report, annual leave, personal leave)
- Medical report (full-day exemption):
  - Exempt day has 0 expected hours
  - Exempt day contributes 0 worked hours to monthly accumulation
  - Daily and monthly balances ignore exempt days
  - Exit suggestion returns null for exempt day
- Personal leave (hourly):
  - Personal leave is entered with `start_time` and `end_time`
  - Personal leave interval is counted as worked time (same rules as normal work intervals)
  - Overlapping personal leave intervals are rejected
  - Personal leave cannot be added on full-day leave dates (medical report / annual leave)
  - Full-day leave cannot be added on dates that already have personal leave intervals
  - From 13.04.2026: max 4h per request (half-day limit)
  - From 13.04.2026: yearly total limited to 27h

## Monthly Calculation

- working_days = number of weekdays in month
- expected = sum(expected hours per weekday, policy-aware by date)
- balance = total_worked - expected

## Deployment Plan

### Phase 1: Pre-Deployment Checklist

- [ ] **Security**: 
  - Set strong JWT_SECRET in production (currently: "change-me-in-production")
  - Use HTTPS for all traffic
  - Update CORS settings for production domain
  - Implement rate limiting on auth endpoints
  
- [ ] **Database**:
  - Create PostgreSQL instance (Neon, Supabase, or managed service)
  - Run migrations (SQLAlchemy models auto-create on startup)
  - Set up automated backups
  - Test connection with production DATABASE_URL

- [ ] **Code**:
  - Remove hardcoded localhost URLs
  - Update API_BASE_URL for frontend (production backend domain)
  - Test build: `npm run build` (frontend) and `python -m pytest` (backend, if tests exist)
  - Verify environment variables for both services

- [ ] **Testing**:
  - Test full auth flow (signup → login → dashboard)
  - Test time entry workflow
  - Test all leave types
  - Verify calculations (daily balance, overtime)

### Phase 2: Backend Deployment

**Option A: Railway.app (Recommended - PostgreSQL included)**

1. Connect Railway to GitHub repo
2. Set environment variables:
   ```
   DATABASE_URL=postgresql://user:password@host:port/dbname
   JWT_SECRET=[strong-random-secret]
   ACCESS_TOKEN_EXPIRE_MINUTES=120
   ```
3. Railway automatically builds and deploys on push
4. Backend URL: `https://[project-name].railway.app`

**Option B: Render.com**

1. Connect GitHub repo
2. Create PostgreSQL database on Render
3. Create Web Service pointing to `/backend` directory
4. Set same environment variables as above
5. Backend URL: `https://[service-name].onrender.com`

**Option C: Self-hosted (AWS EC2, DigitalOcean, etc.)**

1. SSH into server, install Python 3.10+
2. Clone repo, set up venv, install requirements
3. Set environment variables
4. Use Gunicorn + Nginx:
   ```bash
   gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```
5. Configure Nginx as reverse proxy, enable HTTPS (Let's Encrypt)

### Phase 3: Frontend Deployment

**Option A: Vercel (Recommended - Next.js optimized)**

1. Connect GitHub repo to Vercel
2. Set environment variable:
   ```
   NEXT_PUBLIC_API_BASE_URL=https://[backend-domain]
   ```
3. Vercel auto-builds and deploys on push
4. Frontend URL: `https://[project-name].vercel.app`

**Option B: Netlify**

1. Connect GitHub to Netlify
2. Set build command: `npm run build`
3. Set publish directory: `.next`
4. Set environment variable: `NEXT_PUBLIC_API_BASE_URL=https://[backend-domain]`
5. Frontend URL: `https://[project-name].netlify.app`

**Option C: Self-hosted**

1. Build: `npm run build`
2. Deploy `.next` output and `package.json` to server
3. Use PM2:
   ```bash
   npm install pm2 -g
   pm2 start "npm start" --name "working-hours-frontend"
   ```
4. Configure Nginx reverse proxy pointing to port 3000

### Phase 4: Post-Deployment

1. **Domain Setup**:
   - Update DNS records to point to frontend and backend domains
   - Enable auto-renewing SSL/TLS certificates

2. **Monitoring**:
   - Set up error tracking (Sentry recommended)
   - Monitor uptime (Uptime Robot)
   - Monitor database performance

3. **CI/CD**:
   - Auto-deploy on `main` branch push
   - Run tests before deploy (add GitHub Actions workflow if needed)
   - Enable preview deployments for PRs

4. **Backup Strategy**:
   - Database: Automated daily backups (Railway/Render handle this)
   - Store backup location: cloud storage (AWS S3, etc.)

### Deployment Environment Variables

**Backend (.env or service config)**:
```
DATABASE_URL=postgresql+psycopg2://[user]:[password]@[host]:[port]/[dbname]
JWT_SECRET=[strong-32+char-random-string]
ACCESS_TOKEN_EXPIRE_MINUTES=120
ENVIRONMENT=production
```

**Frontend (.env.local or service config)**:
```
NEXT_PUBLIC_API_BASE_URL=https://api.yourdomain.com
NEXT_PUBLIC_ENVIRONMENT=production
```

### Recommended Deployment Architecture

```
User Browser
    ↓ HTTPS
[Vercel / Netlify] → Frontend (Next.js)
    ↓
[Railway / Render] ← Backend (FastAPI)
    ↓
[Neon / Supabase] ← PostgreSQL Database
```

### Migration from SQLite to PostgreSQL

When deploying with production PostgreSQL:

1. Local backup (optional): `sqlite3 working_hours.db .dump > backup.sql`
2. Update `DATABASE_URL` to production PostgreSQL
3. SQLAlchemy auto-creates tables on first connection
4. Data does NOT automatically migrate (new clean database for production)
5. If data migration needed, export from SQLite and import to PostgreSQL separately

### Cost Estimation

- **Railway**: Free tier → ~$5/month (as you scale)
- **Vercel**: Free tier → $20/month (Pro, if needed)
- **Neon**: Free tier → $0.3/compute + storage
- **Total monthly**: ~$5-25 depending on usage

### Quick Deploy Command (for future reference)

Once services are configured:

```bash
# Everything auto-deploys on git push to main
git add .
git commit -m "Production Release"
git push origin main
```
