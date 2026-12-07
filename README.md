# SightSeeking

Wildlife and nature sighting map. React (Vite + TypeScript) frontend, Django backend, Supabase Postgres database.

## Prerequisites (please install)

- Git
- Python 3.11 or newer
- Node.js (current LTS)

## Backend setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` by copying `backend/.env.example`, then fill in `DATABASE_URL`.
Use the Supabase **session pooler** connection string (host contains `pooler.supabase.com`,
port 5432), not the direct connection. Ask the project owner for the password.
Never commit `.env`.

```powershell
python manage.py migrate
python manage.py runserver
```

Check http://127.0.0.1:8000/api/health/ returns `{"status": "ok"}`.

## Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (use `localhost`, not `127.0.0.1`, because of CORS).
Both servers must be running at the same time, each in its own terminal.

## Explore, species and stats API

All are public `GET` endpoints and only count public sightings.

| Endpoint | Purpose |
|---|---|
| `/api/sightings/` | Sightings, filterable with `q` (text search), `species` (id), `category`, `region` (id), `behavior`, `date_from`, `date_to` (`YYYY-MM-DD`, inclusive) |
| `/api/species/` | All species, with `sighting_count` |
| `/api/species/<id>/` | One species: totals, top regions, behaviors, monthly counts, hunting seasons, recent sightings |
| `/api/stats/` | Dashboard data: totals, most spotted species, activity per region, behaviors, sightings per month (last 12) |
| `/api/regions/lookup/?lat=&lon=` | The region a point falls in (used by the report form) |

Region boxes overlap, so a point belongs to the **smallest** box containing it. New and edited
sightings store that region; older rows without one are resolved from their coordinates at query time.

Frontend pages: `/sightings` (filters + clustered map), `/species`, `/species/:id`, `/stats`.
The report form detects the user's location automatically (browser permission required; works on
`localhost` and HTTPS only) and lets them adjust it on a map.

## Workflow

- Do not commit directly to `main`. Create a branch, push it, and open a pull request.
- Run `git status` before every commit and make sure `.env` and `node_modules` are not listed.