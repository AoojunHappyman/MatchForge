# Phase 3 readiness verification

Verified 2026-12-07–08 (Asia/Bangkok). No Phase 4 implementation.

## Results

| Check | Result |
|---|---|
| Fresh checkout and independent runtime | PASS |
| Fresh real StatsBomb Bronze → Silver → Gold | PASS |
| Compose migration → JDBC → API with postgres:18.6-alpine | PASS |
| Repeat warehouse load / preservation after Docker disk move | PASS; all eight table hashes identical |
| Former postgres:18.6 image on this host | Damaged local snapshot; superseded by the supported Alpine default |
| Tests in fresh environment | 76 passed across two runs; details below |
| Lint, formatting and dependency consistency | PASS |

## Fresh checkout

Cloned GitHub main at be408f8ee7601c9a7e9f891786d93a42335ba364 into
D:/Desktop/MatchForge-readiness. No runtime, .venv, credentials or data artifacts
were copied from the original checkout. New credentials were generated locally.

Independently downloaded Python 3.11.14, Java 17.0.21.1 JRE, Windows Hadoop 3.3.5
helpers and PostgreSQL JDBC 42.7.8. Dependencies were installed from
requirements-dev.txt with an editable project installation into a new .venv.
Runtime paths are recorded in reports/readiness/runtime.json in that checkout;
Python's base_prefix, package paths, JAVA_HOME, HADOOP_HOME and TEMP all resolve
inside the new checkout. The real five-row Spark Parquet environment probe passed.

One small code correction was applied to both checkouts: setup_environment.py
accepts --config while preserving the previous default. This enables the probe
to use the same low-memory settings as subsequent pipeline runs.

| Stage | Run ID | CLI wall time |
|---|---|---:|
| Fresh full Bronze/Silver | a7e913faf0a54e4485186f4dbeeb117c | 194.821 s |
| Fresh Gold | a1db91adfce242d9aef024ac7d21872f | 78.127 s |
| First warehouse load into Compose | 8409396feb9548109bc31b9e3464f787 | 26.061 s |
| Repeat warehouse load | 8e2335b03f614701999bf7caac97f0fc | 22.153 s |

All runs succeeded with config/local-low-memory.yaml. Data: all 64 World Cup
2022 matches at StatsBomb revision 4b73468fc5b0f1950f9f66fada70ad3a4f9327cb.
Source files were downloaded anew, then validated and published.

| Warehouse table | Rows |
|---|---:|
| dim_competitions | 1 |
| dim_teams | 32 |
| dim_players | 829 |
| dim_matches | 64 |
| fact_player_match_stats | 1,995 |
| fact_team_match_stats | 128 |
| fact_player_tournament_stats | 680 |
| fact_team_tournament_stats | 32 |

Exact canonical hashes match for all eight tables between loads and after the
Docker disk relocation. Seventeen foreign keys are validated; zero constraints
are unvalidated. Totals match Gold: 172 goals, 3 own goals, 1,453 shots,
155.89854193019994 xG and 68,515 pass attempts.

## Docker recovery and verified configuration

Initially C: filled up during downloads. Pip failed with "No space left on device";
Docker subsequently reported a read-only filesystem and failed WSL startup.
Redirecting pip's TEMP/TMP/cache to D: fixed installation.

With the user's authorization to recover space, two downloaded installers were
moved to D:/Moved-from-C/Downloads-2026-12-07, freeing 558,826,488 bytes.
SHA-256 was verified before/after each move; manifest.json records original and
new paths. No personal documents were moved or deleted.

An attempted offline Docker disk relocation did not succeed; a subsequent move/
junction command was rejected by automatic approval review. No disk relocation
or junction was completed by the agent. The user later moved Docker storage
through Docker Desktop. On 2026-12-08, settings show CustomWslDistroDir as
D:/DockerDesktop/DockerDesktopWSL, with disk/docker_data.vhdx present there.
C: then had approximately 9.2 GB free.

The default postgres:18.6 snapshot remained damaged even after the disk move:
the extracted docker-entrypoint.sh was zero bytes and startup failed with
"exec format error". Architecture matched (amd64/x86_64). The saved image archive
contained the correct 14,577-byte script, isolating the observed discrepancy to
local unpacked image storage. Pull/reload attempts did not resolve it.
No Docker factory reset or volume purge was performed.

The initial successful Compose test used an explicit override with the official
postgres:18.6-alpine image. On 2026-12-08, Alpine was selected as the supported
repository default; the original override is no longer required.
Project: matchforge-readiness; database: 127.0.0.1:55433; API: 127.0.0.1:8001.
The separate failed default-image check was stopped and its container removed;
its empty volume was retained.

## API and automated verification

All 19 required endpoints plus /docs and /openapi.json returned HTTP 200 against
the real Compose warehouse. After Docker moved to D:, the database was restarted,
the API relaunched and all 21 HTTP paths and database hashes checked again.

Post-move HTTP timings, ten sequential warm samples per route:

| Route | Median | Maximum |
|---|---:|---:|
| Player leaderboard, competition 43 / season 106 | 8.417 ms | 10.388 ms |
| Messi match statistics | 10.558 ms | 11.039 ms |
| Analytics overview | 7.643 ms | 8.064 ms |

Timings are local observations, not production concurrency benchmarks.

Two fresh-environment test runs:
- Full suite before Docker recovery: 38 passed, 38 explicitly skipped, 213.16 s.
  Skips were the database integration cases while the database was unavailable.
- Database integration suite after Compose recovery: all 38 previously skipped
  cases passed, 0 skipped, 50.97 s. These ran against isolated test databases
  created inside the Compose PostgreSQL server.

Thus all 76 cases were executed successfully across two runs, not one combined run.
One nonfatal Starlette/httpx TestClient deprecation warning remains.
Ruff lint passes; formatting check reports 57 files formatted; pip check passes.

Artifacts under the fresh checkout:
- reports/readiness/runtime.json, tests.xml, compose-tests.xml
- reports/warehouse/baseline.json, inspection.json, <run_id>.json
- reports/pipeline/<run_id>.json and reports/data_quality/<run_id>.json
- .runtime/*readiness*.log, compose-alpine.log, compose-tests.log
- .runtime/warehouse-after-disk-move.log

## Reproduction

Follow [setup](setup.md) to install independent prerequisites and a new .venv.
For uv-managed Python, use --no-bin to avoid replacing an existing global launcher.
Set TEMP, TMP and PIP_CACHE_DIR to D: before installing/building dependencies.
The Java JRE and Hadoop binaries must exist before dot-sourcing environment.ps1.

From the fresh checkout:

```powershell
. ./scripts/environment.ps1
python scripts/setup_environment.py --config config/local-low-memory.yaml
python -m pitchiq.pipeline.runner run --config config/local-low-memory.yaml
python -m pitchiq.pipeline.runner gold --config config/local-low-memory.yaml
python scripts/setup_jdbc.py
```

Configure an ignored .env from .env.example with new passwords,
DATABASE_PORT=55433 and API_PORT=8001. The committed Compose file selects
postgres:18.6-alpine directly; no override file is needed.

```powershell
docker compose -p matchforge-readiness up -d --wait postgres
python -m alembic upgrade head
python scripts/setup_api_role.py
python -m pitchiq.pipeline.runner warehouse --config config/local-low-memory.yaml
python -m pitchiq.api.main
# In another terminal with the same runtime:
python scripts/inspect_warehouse.py --save-baseline --api-url http://127.0.0.1:8001
python -m pitchiq.pipeline.runner warehouse --config config/local-low-memory.yaml
python scripts/inspect_warehouse.py --compare-baseline --api-url http://127.0.0.1:8001
$env:PITCHIQ_TEST_CONFIG = 'config/local-low-memory.yaml'
$env:MATCHFORGE_TEST_DATABASE = '1'
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m pip check
```

Baseline creation refuses to overwrite an existing baseline. The existing
verification checkout already has one; use --compare-baseline there.

## Readiness conclusion

### Supported default verification — 2026-12-08

Changed docker-compose.yml to postgres:18.6-alpine and applied that file to the
verification checkout. Ran Compose config validation and `up -d --wait` with
only the committed Compose file, without the former override. PostgreSQL was
healthy; Alembic upgrade head completed. Warehouse run
972b02a9a0e442c0b450608e34e6e9ed succeeded in 35.686 seconds. The subsequent
inspection found all eight canonical table hashes identical to the original
baseline and all 21 HTTP paths successful (19 required endpoints plus docs and
OpenAPI). Existing data was preserved. Evidence in the verification checkout:
.runtime/warehouse-default-alpine.log, .runtime/inspection-default-alpine.log,
reports/pipeline/972b02a9a0e442c0b450608e34e6e9ed.json and
reports/warehouse/inspection.json. The earlier 76 passing tests remain applicable;
only the image selection and documentation changed in this follow-up.

Fresh installation and the complete data/API path are verified on the Alpine
Compose configuration, now the supported default. The damaged local snapshot of
the former Debian-based image is not used by this configuration.

Repository changes cover the environment-probe --config option, clarified
fresh-install/temp-directory instructions, the Alpine Compose default and this report.
