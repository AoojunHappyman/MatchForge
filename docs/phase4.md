# MatchForge — Phase 4

## Football Intelligence Frontend & Media Integration

Brand: MatchForge  
Tagline: The Beautiful Game, Engineered.  
Design: Continental Football Editorial  
Prerequisites: Phase 1–3 completed and verified.

## 1. Objective

Build a production-oriented football analytics frontend using the existing FastAPI and PostgreSQL backend.

Transform MatchForge into a distinctive football intelligence product that combines European football editorial design, advanced analytics, authentic player imagery, national team identity, and transparent data engineering.

Google Stitch designs are the primary visual reference.

Preserve existing football metrics and data engineering architecture.

## 2. Scope

In scope:

- Media enrichment pipeline
- Player portraits
- National flags
- Licensed team imagery
- Frontend foundation
- Shared design system
- API integration
- Seven application sections
- Responsive layouts
- Data visualization
- Search, filtering, sorting, and pagination
- Data Lab
- Accessibility
- Testing and performance optimization

Out of scope:

- Authentication
- Paid subscriptions
- Live football feeds
- Machine learning
- Player recommendation algorithms
- Advanced player comparison
- Transfer predictions
- Airflow orchestration
- Unrelated backend refactoring

## 3. Architecture

    StatsBomb Open Data
            |
      Bronze / Silver
            |
      PySpark Gold Layer
            |
        PostgreSQL <--- Media Enrichment
            |
          FastAPI
            |
      Next.js Frontend
            |
      MatchForge Web Application

Gold tables remain the authoritative source for football analytics.

The frontend must not independently redefine or recalculate existing football metrics.

## 4. Technology Stack

| Technology | Purpose |
|---|---|
| Next.js App Router | Frontend framework |
| TypeScript | Type safety |
| Tailwind CSS | Styling |
| shadcn/ui | Accessible UI primitives |
| TanStack Query | API state and caching |
| TanStack Table | Analytical tables |
| Recharts | Data visualization |
| Lucide React | Icons |
| Next.js Image | Image optimization |
| Zod | Runtime validation where needed |
| Vitest | Unit testing |
| Playwright | End-to-end testing |
| FastAPI | Existing backend |
| PostgreSQL | Existing warehouse |
| Wikidata / Wikimedia Commons | Media enrichment |

Inspect existing dependencies before installation.

Pin compatible versions. Avoid unnecessary libraries and duplicate functionality.

## 5. Design System

### 5.1 Creative Direction

Continental Football Editorial.

Combine:

- Premium European football magazines
- Swiss editorial composition
- Modern data journalism
- Professional scouting dossiers
- Scientific football research

Use Google Stitch exports and screenshots as the visual source of truth.

Do not replace the selected design with a generic dashboard template.

### 5.2 Color Tokens

| Token | Value |
|---|---|
| background | #F4F0E6 |
| surface | #FCFAF5 |
| primary | #711D32 |
| primary-dark | #501323 |
| foreground | #232323 |
| secondary | #BA9653 |
| muted | #6E685F |
| border | #D1C8BA |
| stone | #DDD7CB |
| soft-rose | #E8D7DA |
| success | #365C46 |

Define shared CSS variables and semantic design tokens.

Avoid hardcoded repeated color values.

### 5.3 Typography

- Playfair Display: editorial headlines
- Inter: navigation, interface, body, tables
- IBM Plex Mono: statistics and technical metadata

Use readable font sizes:

- Desktop hero: 56–80px
- Page heading: 36–56px
- Section heading: 24–32px
- Body: 15–16px
- Tables: 13–14px
- Metadata: 12–13px

Use tabular numerical alignment.

Do not use monospace for all interface text.

### 5.4 Layout

- Horizontal editorial masthead
- Twelve-column desktop grid
- Asymmetric editorial compositions
- Thin section dividers
- Borderless statistical sections
- Large statistical typography
- Minimal corner radii
- Meaningful photography
- Responsive analytical tables

Avoid:

- Permanent sidebar
- Repetitive KPI cards
- Generic SaaS templates
- Excessive borders
- Heavy shadows
- Glassmorphism
- Unnecessary gradients
- Excessive animation
- Decorative fake charts

## 6. Phase 4.1 — Media Enrichment

### Objective

Enrich existing players and national teams with verified, properly licensed media assets.

Media enrichment must remain independent of football metric calculation.

### 6.1 Sources

Preferred:

- Wikidata
- Wikimedia Commons
- Verified national flag assets

Optional:

- Official team imagery with explicit usage permission

Do not scrape copyrighted sports photographs from arbitrary websites.

Do not assume StatsBomb data permissions include image rights.

### 6.2 Database Schema

Add backward-compatible Alembic migrations.

#### player_media

One record per player media asset.

    media_id
    player_id
    external_entity_id
    asset_type
    image_url
    source_url
    license
    license_url
    attribution
    author
    verification_status
    verified_at
    updated_at

#### team_media

One record per team media asset.

    media_id
    team_id
    external_entity_id
    country_code
    asset_type
    image_url
    source_url
    license
    license_url
    attribution
    author
    verification_status
    verified_at
    updated_at

Supported asset types:

    portrait
    flag
    crest
    team_photo

Use foreign keys referencing existing warehouse dimensions.

Support multiple assets while selecting one verified primary asset per relevant context.

Store licensing metadata individually for each image.

### 6.3 Entity Resolution

Never assume external IDs match StatsBomb IDs.

Match entities using available:

- Player name
- Name aliases
- Nationality
- Team membership
- Birth date, when available
- Historical competition context

Handle Unicode, accents, and ambiguous names.

Verification statuses:

    verified
    pending_review
    rejected
    unavailable

Only verified and appropriately licensed assets may appear in production.

Ambiguous identities must remain unresolved.

### 6.4 Ingestion Requirements

Implement a lightweight reusable Python media enrichment module.

Requirements:

- Configurable providers
- HTTP timeouts
- Retry and backoff
- Rate limiting
- Local metadata caching
- Idempotent database writes
- Manual mapping overrides
- Media coverage reporting
- Graceful provider failure handling

Never fetch external media providers on every frontend page request.

Do not expose arbitrary external URL fetching.

Validate media URLs and restrict permitted hosts.

### 6.5 Initial Coverage

For the initial World Cup 2022 dataset:

- Provide flags for all supported national teams.
- Prioritize verified portraits for leading players.
- Gradually expand portrait coverage.
- Include historical team photographs where suitable and licensed.

Do not block frontend completion because some player portraits are unavailable.

### 6.6 Fallbacks

Player:

- Neutral silhouette or initials

Team:

- National flag
- Team initials when flag is unavailable

Team photograph:

- Editorial typography-based hero

Never substitute another person's photograph.

Do not generate fake portraits of real football players.

### 6.7 API Integration

Extend existing response models with nullable media fields.

Example:

    {
      "player_id": 123,
      "player_name": "Example Player",
      "media": {
        "portrait_url": null,
        "source_url": null,
        "license": null,
        "attribution": null
      }
    }

Preserve existing API compatibility.

Add endpoints only when existing endpoints cannot efficiently provide required media information.

Avoid N+1 database queries.

## 7. Phase 4.2 — Frontend Foundation

Create a frontend directory within the existing repository.

Suggested structure:

    frontend/
      app/
        layout.tsx
        page.tsx
        players/
          page.tsx
          [id]/page.tsx
        teams/
          page.tsx
          [id]/page.tsx
        matches/
          page.tsx
          [id]/page.tsx
        leaderboards/
          page.tsx
        data-lab/
          page.tsx
      components/
        layout/
        editorial/
        analytics/
        charts/
        tables/
        filters/
        media/
        states/
        ui/
      features/
        overview/
        players/
        teams/
        matches/
        leaderboards/
        data-lab/
      lib/
        api/
        formatters/
        metrics/
        config/
      hooks/
      types/
      public/
      tests/
      package.json
      .env.example

Adapt structure to existing repository conventions.

Do not create unused placeholder modules.

### Shared Components

Implement reusable components for:

- Editorial masthead
- Navigation
- Competition selector
- Season selector
- Editorial heading
- Statistical strip
- Player portrait
- National flag
- Team identity
- Analytical table
- Metric tooltip
- Filter controls
- Pagination
- Chart container
- Loading skeleton
- Empty state
- Error state
- Media attribution
- Footer

Prefer composition over duplicated page-level implementations.

## 8. API Integration

Inspect actual FastAPI OpenAPI schema and Phase 3 reports.

Do not assume all proposed endpoints or fields exist.

Implement a centralized typed API client.

Requirements:

- Configurable API base URL
- Typed request and response models
- Request cancellation
- Timeout handling
- Consistent error handling
- Query caching
- Stable query keys
- Pagination support
- Runtime validation where appropriate

Reuse the existing API endpoints.

Do not expose database credentials in frontend code.

Use server components where appropriate and client components for interactive filters and charts.

Do not fetch the entire dataset when server-side pagination is available.

### Global Dataset Context

Synchronize competition and season filters across pages.

Prefer URL search parameters for:

    competition_id
    season_id
    team_id
    position
    min_minutes
    min_passes
    search
    sort_by
    sort_order
    page
    page_size

Use actual available competitions and seasons from the API.

Preserve shareable URLs and browser navigation behavior.

Reset pagination when filters change.

## 9. Page Requirements

### 9.1 Overview

Route:

    /

Editorial headline:

The Game, Decoded.

Purpose:

Provide a comprehensive tournament overview.

Required:

- Competition and season context
- Dataset coverage
- Matches analyzed
- Players indexed
- Teams
- Total goals
- Total xG
- Goals versus xG chart
- Top goalscorers
- Leading chance creators
- Recent historical match results
- Tournament statistics
- Data attribution

Media:

- Featured leading-player portrait
- Player headshots in rankings
- National flags in team statistics and results

Use a magazine-inspired asymmetric composition.

Distinguish historical results from live data.

### 9.2 Player Explorer

Route:

    /players

Editorial headline:

Beyond the Numbers.

Required filters:

- Search
- Team
- Position
- Minimum minutes
- Competition
- Season

Required table fields, where available:

    rank
    player
    team
    position
    minutes
    goals
    assists
    xg
    xa
    xg_per90
    pass_completion_pct

Requirements:

- Player portraits
- National flags
- Server-side filtering
- Sorting
- Pagination
- Sticky table headers
- Responsive horizontal scrolling
- Clickable player rows

Heatmap-style highlighting is optional.

Do not claim tournament percentiles unless calculated across the correct population.

### 9.3 Player Intelligence Profile

Route:

    /players/[id]

Create an editorial scouting dossier.

Hero:

- Large verified player portrait
- Oversized player name
- National flag
- Team
- Position
- Competition
- Appearances
- Minutes played

Analytics:

- Goals
- Assists
- Expected goals
- Expected assists
- Chances created
- Goals versus xG
- Assists versus xA
- Per-90 metrics
- Passing performance
- Match-by-match performance
- Match history

Show jersey number only when supported by the selected match or competition data.

Do not display unsupported biographical details.

Player comparison belongs to Phase 5.

### 9.4 Team Intelligence

Routes:

    /teams
    /teams/[id]

Editorial headline:

The Art of the Game.

Team directory:

- Searchable team list
- National flags
- Competition context
- Key team statistics

Team profile:

- National flag
- Verified team crest when permitted
- Licensed historical team photograph when available
- Matches played
- Wins, draws, losses
- Goals for and against
- xG and xGA
- xG difference
- Clean sheets
- Pass completion
- Match history

Main visualization:

Attacking versus Defensive Performance Matrix.

Compare teams using xG per match and xGA per match.

Clearly indicate axes and favorable directions.

Use actual competition coverage.

Avoid invented formations or tracking data.

### 9.5 Match Center

Routes:

    /matches
    /matches/[id]

Editorial headline:

The Matchday Report.

Match archive:

- Competition and season filters
- Team filter
- Match stage filter, when supported
- Match date
- Historical results
- National flags

Match detail:

- Home and away team flags
- Large editorial team names
- Central scoreboard
- Match date
- Competition stage
- Venue when available
- Extra-time status when available
- Penalty shootout result

Separate regular match goals from shootout goals.

Mirrored match comparison:

- Expected goals
- Total shots
- Shots on target
- Pass completion
- Chances created

Player performance matrix:

- Portrait
- Player
- Team
- Minutes
- Goals
- Assists
- xG
- xA
- Chances created

Align home and away values symmetrically.

Use comparable chart scales.

Do not display unsupported match events, shot maps, or passing networks.

### 9.6 Leaderboards

Route:

    /leaderboards

Editorial headline:

The Standard of Excellence.

Provide player and team ranking tabs.

Filters:

- Competition
- Season
- Ranking metric
- Minimum minutes
- Minimum attempted passes
- Team and position where applicable

Supported metrics:

- Goals
- Assists
- xG
- xA
- xG per 90
- xA per 90
- Chances created
- Pass completion
- Team xG difference

Highlight the leading performer using:

- Verified player portrait or team flag
- Large editorial rank
- Selected metric
- Supporting statistics

Remaining rankings use a compact analytical table.

Apply all eligibility filters before ranking.

Handle ties consistently.

Do not display ineligible players in filtered results.

### 9.7 Data Lab

Route:

    /data-lab

Editorial headline:

Behind the Beautiful Game.

Purpose:

Expose the engineering foundation behind MatchForge.

Required sections:

#### Data Architecture

    StatsBomb
      → Bronze
      → Silver
      → Gold
      → PostgreSQL
      → FastAPI
      → Next.js

#### Dataset Catalogue

- Competition coverage
- Season coverage
- Available tables
- Source information
- Data refresh timestamp

#### Pipeline Observatory

Where verified reports exist:

- Latest successful run
- Processing duration
- Processed record counts
- Execution history

#### Data Quality

- Schema validation
- Primary key uniqueness
- Referential integrity
- Duplicate detection
- Metric reconciliation

#### Benchmarks

Display actual measured benchmark results from previous phases.

Include hardware, dataset scope, and measurement context.

#### Methodology

- Metric definitions
- Known data limitations
- Source attribution
- Image licensing methodology

Expose only sanitized and verified report metadata.

Add a read-only metadata endpoint if required.

Never expose raw logs, secrets, internal filesystem paths, or infrastructure credentials.

Do not simulate live pipeline monitoring.

## 10. Data Visualization Standards

Use Recharts and accessible custom components where appropriate.

Supported visualizations:

- Horizontal bar charts
- Mirrored comparison bars
- Line charts
- Scatter plots
- Statistical strips
- Analytical tables

Requirements:

- Accurate scales
- Meaningful units
- Clear legends
- Readable axis labels
- Responsive dimensions
- Accessible tooltips
- Consistent decimal precision
- Text alternatives for important information

Burgundy: primary series.

Muted Gold: comparison series.

Neutral tones: secondary context.

Do not rely exclusively on color to communicate meaning.

Avoid misleading truncated scales and unsupported chart data.

## 11. Data Integrity

All production football statistics must originate from the existing backend.

Requirements:

- No production mock data
- No fabricated live statistics
- No fake pipeline activity
- No unsupported scouting scores
- No synthetic player photographs
- Preserve null values
- Display unavailable metrics as N/A
- Display actual zero values as zero
- Exclude shootouts where required by existing metric definitions
- Preserve API pagination and filtering semantics

Do not silently change Phase 2 metric formulas.

If an API capability is missing:

1. Inspect existing warehouse data.
2. Add the smallest necessary backward-compatible backend extension.
3. Test the extension.
4. Document the change.

If required source data is unavailable, omit or disable the unsupported feature.

## 12. Responsive Design

Test at minimum:

    1440px desktop
    1024px laptop
    768px tablet
    390px mobile

Requirements:

- Responsive horizontal masthead
- Mobile navigation
- Stacked editorial sections
- Readable charts
- Accessible filters
- Horizontal scrolling for wide tables
- No unintended page overflow
- Responsive portraits
- Proper image aspect ratios

Do not simply scale down the desktop layout.

## 13. UX and Accessibility

Every data-driven page must support:

- Loading state
- Empty state
- Error state
- Retry action
- Missing-data state
- Image fallback

Requirements:

- WCAG AA contrast target
- Keyboard navigation
- Visible focus indicators
- Semantic HTML
- Form labels
- Accessible table headers
- Descriptive image alternative text
- Reduced-motion support

Do not make core statistics dependent on hover interaction.

## 14. Performance

Requirements:

- Optimize player portraits and team images.
- Configure approved Next.js remote image hosts.
- Lazy-load non-critical media.
- Prevent image layout shifts.
- Avoid unnecessary client-side JavaScript.
- Avoid duplicate API requests.
- Cache appropriate historical data.
- Use server-side pagination.
- Avoid excessive chart rendering.

Measure representative pages using Lighthouse.

Targets, measured under documented conditions:

- Performance score: at least 85
- Accessibility score: at least 90
- LCP: approximately 2.5 seconds or less
- CLS: 0.1 or less

Report actual results and measurement limitations.

Do not fabricate benchmark scores.

## 15. Security

- Never expose database credentials.
- Validate frontend configuration.
- Restrict external image hosts.
- Prevent arbitrary URL proxying.
- Sanitize externally sourced metadata.
- Preserve backend request validation.
- Configure CORS appropriately.
- Do not expose internal report contents without sanitization.
- Store secrets outside Git.

## 16. Testing

### Unit Tests

- API client
- Metric formatting
- Missing-value formatting
- Query parameter handling
- Filter state
- Image fallbacks
- Media metadata validation

### Integration Tests

- Existing API compatibility
- Player and team media responses
- Media entity mapping
- Competition and season selection
- Player filtering
- Pagination and sorting
- Match score rendering
- Shootout result rendering
- Data Lab report integration

### End-to-End Tests

Verify:

1. Open Overview using real API data.
2. Change competition or season.
3. Search and filter players.
4. Open a player profile.
5. Open a team profile.
6. Browse matches and open match details.
7. Change leaderboard metric and eligibility filters.
8. Open Data Lab.
9. Handle unavailable API responses.
10. Verify mobile navigation.
11. Verify image fallbacks.
12. Verify shareable filter URLs.

Run existing backend regression tests.

Use deterministic fixtures for automated tests and a separate real-data smoke test.

## 17. Implementation Plan

### Step 1 — Inspection

- Inspect repository.
- Read Phase 3 report and OpenAPI schema.
- Inspect Google Stitch reference assets.
- Confirm available data.
- Identify minimal backend extensions.

### Step 2 — Media Enrichment

- Implement media migrations.
- Implement provider integration.
- Resolve verified player identities.
- Map national flags.
- Store licensing information.
- Extend API responses.
- Generate media coverage report.

### Step 3 — Frontend Foundation

- Initialize Next.js.
- Configure design tokens and typography.
- Implement navigation and shared components.
- Implement typed API client.
- Implement global dataset context.

### Step 4 — Core Analytics

- Implement Overview.
- Implement Player Explorer.
- Implement Player Intelligence Profile.
- Implement Team Intelligence.

### Step 5 — Match and Ranking Features

- Implement Match Archive.
- Implement Match Center.
- Implement Leaderboards.

### Step 6 — Engineering Transparency

- Implement Data Lab.
- Expose sanitized pipeline reports.
- Document methodologies and attribution.

### Step 7 — Verification

- Run frontend tests.
- Run backend regression tests.
- Test real API integration.
- Verify responsive layouts.
- Capture representative screenshots.
- Measure frontend performance.
- Complete acceptance criteria.

## 18. Acceptance Criteria

### Media

- [ ] AC01: Media database migrations execute successfully.
- [ ] AC02: National flags are available for supported national teams.
- [ ] AC03: Verified player portraits appear correctly.
- [ ] AC04: Missing media uses appropriate fallbacks.
- [ ] AC05: Image licensing and attribution are documented.
- [ ] AC06: Media enrichment is idempotent.

### Frontend

- [ ] AC07: Next.js application builds successfully.
- [ ] AC08: Continental Football Editorial design is implemented.
- [ ] AC09: Frontend uses real FastAPI data.
- [ ] AC10: All seven application sections are implemented.
- [ ] AC11: Competition and season context is consistent.
- [ ] AC12: Search, filtering, sorting, and pagination work.
- [ ] AC13: Player and team profiles display accurate metrics.
- [ ] AC14: Match Center distinguishes match goals and shootouts.
- [ ] AC15: Leaderboard eligibility filters are respected.
- [ ] AC16: Missing values display correctly.
- [ ] AC17: Data Lab uses verified engineering metadata.
- [ ] AC18: No unsupported or fabricated production statistics exist.

### Quality

- [ ] AC19: Desktop, tablet, and mobile layouts work.
- [ ] AC20: Loading, error, empty, and fallback states work.
- [ ] AC21: Core navigation is keyboard accessible.
- [ ] AC22: Frontend linting and type checking pass.
- [ ] AC23: Frontend automated tests pass.
- [ ] AC24: Existing backend regression tests pass.
- [ ] AC25: Real-data end-to-end smoke test passes.
- [ ] AC26: Actual performance results are documented.
- [ ] AC27: Phase 4 documentation is complete.

## 19. Documentation Deliverables

    docs/PHASE_4.md
 
The Phase 4 report must include:

- Implemented pages
- Changed files
- Backend extensions
- Actual API integration results
- Media coverage
- Unresolved player mappings
- Image licensing limitations
- Test results
- Performance measurements
- Acceptance criteria status
- Known limitations
- Reproduction commands
- Representative screenshots

## 20. Definition of Done

Phase 4 is complete when the frontend is functional using real MatchForge data and all mandatory acceptance criteria are verified.

Do not mark unexecuted tests as passed.

Document genuine blockers explicitly.

Prioritize:

1. Data correctness
2. Design fidelity
3. Usability
4. Media integrity
5. Maintainability
6. Performance

Preserve Phase 1–3 functionality.

Do not implement Phase 5.

---

MatchForge

The Beautiful Game, Engineered.

Football Culture. Statistical Intelligence. Data Engineering.