# MatchForge web application

The Phase 4 frontend lives in `frontend/`. Verified runtime: Node 24.19.0 and
npm 11.17.0. Install exact dependencies with `npm ci`. The existing Python 3.11
environment and a populated Phase 3 PostgreSQL warehouse are prerequisites.

## Backend and media

From the repository root, after following [setup.md](setup.md):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
. ./scripts/environment.ps1
# Start your configured PostgreSQL service if necessary:
# Native: python scripts/start_local_postgres.py
# Compose: docker compose up -d --wait postgres
python -m alembic upgrade head
python scripts/setup_api_role.py
python -m pitchiq.media.enrich --mapping config/media.json
python scripts/verify_phase4.py
python -m pitchiq.api.main
```

Keep database secrets in root `.env`. The API uses its SELECT-only role; media
enrichment uses the warehouse owner. Migration `0002` adds separate media tables.
Metadata is cached under `data/media/cache`; coverage is written to
`reports/media/coverage.json`. Provider failures preserve existing verified assets.

`config/media.json` is the reviewed mapping override: StatsBomb player ID/name,
external name, Wikidata ID, citizenship and tournament team must agree. It also
maps the 32 national flags. Unknown identities stay unresolved. To refresh cached
metadata, supply a new cache directory through `Wikimedia(cache=...)`, review
changes, then rerun. Update [media_attribution.md](media_attribution.md) using
the verification script. Providers are never queried during API page requests.

## Frontend

In a second terminal:

```powershell
cd frontend
npm ci
# Once, if .env.local does not already exist:
Copy-Item .env.example .env.local
npm run build
npm run start
# Development alternative: npm run dev
```

Open [MatchForge](http://127.0.0.1:3000). `API_BASE_URL` must be an origin without
credentials, default `http://127.0.0.1:8000`. Set it before building and starting.
Next.js proxies fixed `/api/v1/*` paths and fetches initial data server-side for
Overview and Player Explorer. No database credentials reach the browser. Browser
requests use the same origin; direct cross-origin API use requires explicit
`CORS_ORIGINS` in the backend configuration.

Competition, season and filters use shareable URL parameters. Historical queries
are cached for five minutes by TanStack Query. Player tables paginate on the
server (20 rows). Bounded team/options lists contain at most 100 rows. Fonts are
bundled locally. Next/Image allows only Commons upload and thumbnail hosts.
Missing media uses initials. No Phase 5 features are implemented.

Data Lab projects allowlisted fields from reports tied to published Gold run IDs.
Set `MATCHFORGE_REPORTS_DIR` for another report root. Missing artifacts display
unavailable evidence. Never copy raw logs into a public static directory.

## Verification

With API and production frontend running:

```powershell
# Repository root
. ./scripts/environment.ps1
$env:MATCHFORGE_TEST_DATABASE = '1'
$env:PITCHIQ_TEST_CONFIG = 'config/local-low-memory.yaml'
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python scripts/verify_phase4.py

cd frontend
npm run lint
npm run typecheck
npm run test
npm run build
# Optional: place browser downloads on a drive with sufficient space.
$env:PLAYWRIGHT_BROWSERS_PATH = 'D:\Desktop\MatchForge\.runtime\playwright'
npx playwright install chromium
npm run test:e2e
```

Units/database integration use deterministic fixtures; browser smoke tests use
the real pinned WC2022 dataset. Database tests create/remove an isolated test
database and require local create-database privileges. Raw artifacts remain in
ignored `reports/phase4`, `frontend/test-results`, and `frontend/playwright-report`.

Example Lighthouse reproduction from `frontend/` (adjust Chrome location):

```powershell
$env:CHROME_PATH = 'D:\Desktop\MatchForge\.runtime\playwright\chromium-1255\chrome-win64\chrome.exe'
npx lighthouse 'http://127.0.0.1:3000/?competition_id=43&season_id=106' --chrome-flags='--headless --no-sandbox' --only-categories=performance,accessibility --output=json --output-path='../reports/phase4/lighthouse-overview.json'
```

Measure serially after Spark/tests finish. Conditions and limitations are in
[phase4_report.md](phase4_report.md).
