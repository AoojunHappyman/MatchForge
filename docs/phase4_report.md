# Phase 4 engineering report

Completion review: **2026-12-11, Asia/Bangkok**. Specification:
[phase4.md](phase4.md), the supplied file's actual name. Phase 4 is implemented;
Phase 5 is not. Reference illustrations guide appearance, never production numbers.

## Implementation checklist

- [x] Inspect Phase 1–3 contracts, reports, runtime, warehouse and supplied designs.
- [x] Media migration, verified mappings, provider cache and coverage audit.
- [x] Additive API enrichment and sanitized engineering metadata.
- [x] Shared editorial frontend and seven real-data sections.
- [x] Automated tests, real-data smoke, responsive inspection and performance.
- [x] Record actual results, acceptance criteria and reproduction instructions.

Initial warehouse: 64 matches, 32 teams, 829 indexed players; 680 players with
Gold tournament statistics. No Phase 1–3 football metric formulas were changed.

## Delivered application

| Section | Routes | Implemented behavior |
|---|---|---|
| Overview | `/` | Editorial hero, verified leading portrait, coverage strip, goals/xG comparison, scoring/creation leaders, historical results and methodology |
| Player Explorer | `/players` | Search, team/position/minute filters, server sorting and pagination, portraits/flags and profile links |
| Player Intelligence | `/players/[id]` | Position, appearances/starts/minutes, scoring/creation totals, per-90, passing and chronological match xG/history |
| Team Intelligence | `/teams`, `/teams/[id]` | Searchable directory, flags, normal/extra-time W/D/L, separate shootout counts, xG/xGA matrix and match archive |
| Match Center | `/matches`, `/matches/[id]` | Team/stage filtering, date/venue/score, separate shootout winner, comparable mirrored bars and paginated player matrix |
| Leaderboards | `/leaderboards` | Player/team views, metric and eligibility filters, leading performer and stable ordered results |
| Data Lab | `/data-lab` | Architecture, eight-table catalogue, published source revision, linked runs, actual quality checks, benchmarks and methodology |

The cream/burgundy/gold palette, Playfair Display/Inter/IBM Plex Mono typography,
horizontal masthead, thin rules, asymmetric composition and compact tables follow
the supplied Continental Football Editorial references. Fonts are local. Shared
components cover identity/media, headings, statistical strips, filters, tables,
pagination, charts, loading/error/empty states and navigation. Accessible chart
value tables avoid making statistics dependent on hover.

Next.js App Router, TypeScript, Tailwind, a shadcn-style Radix Slot/CVA button,
TanStack Query/Table, Recharts, Lucide, Next/Image and Zod are installed with exact
versions and a lockfile. Overview and Player Explorer preload real API data on
the server and hydrate the shared query cache. Other interactive sections use the
same typed client. URLs preserve competition/season and filter state; filters
reset pagination. The browser never receives warehouse credentials.

## Backend extensions and integrity

- Alembic `0002`: independent `player_media`/`team_media` tables, dimension foreign
  keys, verification checks and one primary asset per entity/type, with support
  for additional assets. Upgrade → downgrade → upgrade was tested in an isolated DB.
- Media is fetched in batches for the current API page. Existing row fields and
  routes remain; nullable media and team/opponent names are additive.
- Overview sums existing Gold goals/xG/shots and distinguishes indexed versus
  participating players. It does not recalculate xG, xA, minutes or per-90.
- A match `stage` filter and `/analytics/options` expose actual supported values.
- `/metadata/data-lab` projects allowlisted report fields tied to published run
  IDs. No raw logs, filesystem paths, credentials or fabricated activity are served.
  Retained shared dimensions show warehouse-wide counts; facts follow context.

Actual checks against the SELECT-only API and PostgreSQL:

| Check | Observed result |
|---|---|
| Matches / teams | 64 / 32 |
| Indexed / participating players | 829 / 680 |
| Player-match / team-match rows | 1,995 / 128 |
| Player-tournament / team-tournament rows | 680 / 32 |
| Goals / shots, excluding shootouts | 172 / 1,453 |
| Total xG | 155.89854193019997 |
| Messi | 7 goals, 3 assists, xG 6.031649225 |
| Argentina W/D/L | 4 / 2 / 1 after normal/extra time; 2 separate shootout wins |
| Final, match 3869685 | Argentina 3–3 France; Argentina shootout winner |
| Eligibility, ≥450 minutes and ≥200 passes | 40 rows; every row eligible and xA ordered descending |
| Gold validation evidence | PASS, 115 checks, 20 documented warnings |

Published Gold run: `2c65eaa7f6a8408fbcd02e2c4dc639e4`; Silver run:
`edeec1b2d6eb427abdb8891fda2b0f18`; StatsBomb revision:
`4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`.
Data Lab preserves the recorded pipeline durations of **155.219 s** for Silver
and **76.400 s** for Gold. The separately instrumented Silver benchmark records
234,637 input events and 154.726 s total; those are different measurement scopes.

## Media coverage and licensing

| Asset | Verified coverage | Fallback |
|---|---|---|
| National flags | 32 / 32 teams (100%) | Team initials on image failure |
| Player portraits | 2 / 829 indexed players (0.24%); both leading scorers | Player initials |
| Team photos / crests | None selected | Editorial typography and national flag |

Verified mappings: StatsBomb **3009 → Q21621995** (Kylian Mbappé, France) and
**5503 → Q615** (Lionel Messi, Argentina). Names/aliases and citizenship were
checked against Wikidata and warehouse team membership. Each P18 image was
resolved through Commons image metadata; per-asset licence, author, source and
attribution are stored. The exact assets and all flag licences are listed in
[media_attribution.md](media_attribution.md).

The remaining **827 indexed players**, including 678 participating players, have
no selected portrait mapping. They are not falsely marked verified. Examples
visible in the UI include Giroud, Álvarez and Griezmann. No failed mappings remain
among the two attempted portraits and 32 flags. Portraits are illustrative and
can date from a different season; they are not claimed to be World Cup 2022 photos.

Enrichment uses timeout, retry/backoff, rate limiting, metadata caching and manual
mapping overrides. Permitted Wikimedia hosts and licence classes are checked;
external HTML is reduced to text. A repeated real enrichment produced **0 changed
rows**, with identical contents and timestamps for all 34 assets. The API performs
no provider lookups. Missing/failed media, pending/rejected assets and mismatched
identities are covered by tests. Flag insignia may carry non-copyright restrictions.
Screenshot image portions retain the licences of their Commons contributors.

## Executed verification

| Command / check | Actual result |
|---|---|
| Full backend regression, PostgreSQL/JDBC enabled | **85 passed**, 268.42 s |
| Updated warehouse/API suite, including new media checks | **40 passed**, 53.57 s |
| Final media unit suite | **10 passed**, 0.43 s |
| Vitest | **8 passed** |
| Real-data Playwright | **7 passed**, 16.4 s; includes 36 route/viewport visits |
| Next.js production build | Passed; all application routes generated |
| Frontend ESLint / TypeScript | Passed |
| Ruff check / format check | Passed |
| Python dependency check | No broken requirements |
| Production npm audit | 0 reported vulnerabilities |
| Real API/media audit | PASS; unchanged Gold figures and idempotent media |

The test runs overlap: **85 + 40 + 10 is not a unique-test total**. The full suite
ran before the final two integration cases and additional media case; affected
suites were then rerun. No skipped PostgreSQL regression is counted as passed.
The existing FastAPI/Starlette TestClient httpx deprecation warning remains.

Playwright uses real FastAPI/PostgreSQL data for all seven sections, pagination,
column sorting, name/team/position filters, player/team profiles, match final,
leaderboard eligibility, Data Lab and shareable URLs. Separate intercepted error
and image requests test loading, API failure/retry, empty results and image
fallback. Keyboard checks cover skip navigation and dataset controls. Layouts
were tested at **1440, 1024, 768 and 390 px**, including mobile navigation and
absence of document-level horizontal overflow. Wide tables scroll internally.

Evidence: `reports/phase4-backend-tests.xml`, `reports/phase4-api-tests.xml`,
`reports/phase4-media-tests.xml`, `reports/phase4/real-data.json`, exported OpenAPI,
and the Playwright report. Machine-readable selected evidence is retained in
[validation.json](phase4/validation.json); raw local reports are intentionally ignored.

## Performance measurements

Final measurements: Lighthouse **13.8.0**, Chrome **159**, production Next.js on
loopback with native PostgreSQL. Mobile emulation: 412×823, DPR 1.75, 4× CPU
slowdown, simulated 150 ms RTT / 1,638.4 Kbps throughput. Host: Windows, AMD64
Family 25 Model 68, 16 logical CPUs. API/data and Next image caches were warm;
Lighthouse used a fresh browser page. These are local lab measurements, not field
Core Web Vitals or a public-network performance guarantee.

| Page | Performance | Accessibility | LCP | CLS | TBT |
|---|---:|---:|---:|---:|---:|
| Overview | **91** | **100** | **2.495 s** | **0.000** | 310 ms |
| Player Explorer | **94** | **100** | **0.903 s** | **0.017** | 292 ms |

Both representative pages meet the requested lab targets. Initial client-only
loading scored 59 with CLS 1.01. Server preloading improved it, but a repeated
measurement exposed a whole-page Suspense fallback (scores 64/62, CLS about 1).
Separating masthead/content loading boundaries removed that shift. The table
above uses the subsequent `lighthouse-*-stable.json` results, not the best earlier
sample. Other routes were functionally/responsively tested, not individually
Lighthouse-certified. Overview LCP is close to the 2.5 s target; remote hosting
and cold media caches should be measured before public deployment.

## Acceptance criteria

| AC | Status | Evidence |
|---|---|---|
| 01 Media migrations | PASS | Native upgrade and isolated upgrade/downgrade/upgrade |
| 02 National flags | PASS | 32 verified flags |
| 03 Verified portraits | PASS | Mbappé/Messi provider checks and rendered screenshots |
| 04 Fallbacks | PASS | Initials plus unit/E2E image failure checks |
| 05 Licensing | PASS | Per-asset DB fields and attribution document |
| 06 Idempotency | PASS | 34 assets unchanged on repeat, including timestamps |
| 07 Production build | PASS | Next build |
| 08 Editorial design | PASS | Reference-led tokens/layout and screenshot review |
| 09 Real API | PASS | Native PostgreSQL/FastAPI browser tests |
| 10 Seven sections | PASS | Nine functional routes across seven sections |
| 11 Dataset context | PASS | Actual selectors, URL preservation and navigation |
| 12 Filtering/sorting/paging | PASS | Real player, position, stage, order and page tests |
| 13 Accurate profiles | PASS | Gold/API checks including Messi and Argentina |
| 14 Shootouts | PASS | 3–3 final plus separate Argentina shootout winner |
| 15 Eligibility | PASS | Thresholds before ordering; 40 eligible real rows |
| 16 Missing values | PASS | Null → N/A, zero remains zero; formatter tests |
| 17 Verified Data Lab | PASS | Published run linkage, actual checks/counts/benchmarks |
| 18 No fabricated statistics | PASS | Existing Gold/API fields only; unsupported facts omitted |
| 19 Responsive layouts | PASS | Four widths, all routes, overflow assertions |
| 20 UI states | PASS | Loading/error/retry/empty/image fallback tests |
| 21 Keyboard access | PASS | Native controls, visible focus, skip/nav tests |
| 22 Lint/types | PASS | ESLint and tsc |
| 23 Frontend tests | PASS | Vitest and Playwright |
| 24 Backend regression | PASS | Full and affected integration/media suites |
| 25 Real-data smoke | PASS | Seven browser cases and API audit |
| 26 Actual performance | PASS | Documented final Lighthouse measurements |
| 27 Documentation | PASS | Report, setup, API notes, attribution and screenshots |

## Limitations and blockers

No unresolved implementation blocker. Portrait coverage is intentionally partial;
there are no selected licensed team photos or crests. Only WC2022 (43/106) is
published locally, so real selectors expose one competition/season rather than
inventing alternatives. Gold's 20 invalid position intervals and stoppage-time
minute convention remain unchanged. Shootout kick totals and an explicit
extra-time status are not in the warehouse and are not fabricated. Ordered
leaderboard positions are not percentile/scouting scores.

Data Lab needs existing local verified report artifacts; a warehouse-only
deployment explicitly shows unavailable evidence. Browser verification used
Chromium, not Safari/Firefox. Lighthouse automated accessibility checks do not
replace a complete assistive-technology audit. Public deployment, authentication,
live feeds and Phase 5 comparison/recommendation features remain outside scope.

## Changed files and reproduction

- `frontend/`: App Router pages, shared editorial/media/table/chart/UI components,
  seven feature modules, typed API/query/formatting/server-preload utilities,
  design CSS, exact dependency lockfile and unit/browser tests.
- `src/pitchiq/media/{models,provider,enrich}.py`, package initializer;
  `migrations/versions/0002_media.py`; `config/media.json`.
- `src/pitchiq/api/{enrichment,lab}.py` and additive edits to
  `{repositories,routers,schemas}.py`.
- `scripts/verify_phase4.py`, `tests/unit/test_media.py`, extensions to
  `tests/integration/test_warehouse_api.py`, `.gitignore`.
- `README.md`, `docs/api_reference.md`, `docs/frontend_setup.md`,
  `docs/media_attribution.md`, this report and `docs/phase4/` evidence.
  The supplied `docs/phase4.md` specification is preserved.

Complete commands are in [frontend_setup.md](frontend_setup.md). The essential
sequence is migration → SELECT-role grants → media enrichment → real-data audit →
FastAPI → `npm ci` → `npm run build` → `npm run start`. Validation commands are
`python -m pytest -q`, Ruff, `npm run lint`, `npm run typecheck`, `npm run test`,
and `npm run test:e2e` against running services.

## Representative screenshots

[Overview desktop](phase4/screenshots/overview-1440.png) ·
[Overview mobile](phase4/screenshots/overview-390.png) ·
[Player Explorer](phase4/screenshots/players-1440.png) ·
[Player profile](phase4/screenshots/profile-1440.png) ·
[Team intelligence](phase4/screenshots/team-1440.png) ·
[Match Center](phase4/screenshots/match-1440.png) ·
[Leaderboards](phase4/screenshots/leaderboard-1440.png) ·
[Data Lab](phase4/screenshots/data-lab-1440.png).
