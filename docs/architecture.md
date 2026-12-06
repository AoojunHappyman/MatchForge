# MatchForge Phase 1 architecture

The repository is MatchForge; the `pitchiq` Python package and CLI preserve the
supplied specification's naming. Only the Bronze/Silver engineering foundation is
implemented. There is no Gold layer, dashboard, API, database or 360 processing.

## Data flow

Pinned StatsBomb Git revision → bounded HTTP ingestion → immutable Bronze JSON +
manifest → explicit Spark JSON schemas → nine normalized DataFrames → quality gate
→ staged Snappy Parquet → read-back/schema/row-equivalence checks → publication.
Invalid records flow to run-specific quarantine. Every CLI execution writes JSON
pipeline and quality reports, including failures, dry runs and status requests.
Commands without Silver validation explicitly report NOT_RUN or BRONZE_VERIFIED.

## Components and decisions

- `ingestion/client.py`: retries GET on 429/temporary server errors and connection
  failures, configurable timeout, atomic byte-preserving replacement. Each worker
  owns its HTTP session. A bounded thread pool downloads events and lineups.
- `ingestion/manifest.py`: serialized atomic manifest updates with SHA-256, source
  revision, URL, size, UTC download time, status and error. Cache hits rehash files.
- `ingestion/downloader.py`: verifies competition identity, sorts match IDs, selects
  deterministic smoke scopes and checks every required file before transformation.
- `schemas/__init__.py`: explicit source and Silver contracts. Related declarations
  are consolidated rather than spread across trivial empty modules.
- `processing/tables.py`: native Spark nested extraction, explosion, joins and
  derivations. Raw array objects are retained as JSON strings with source filenames.
  Unknown additive fields remain in lineage; incompatible known types fail parsing.
  Original file bytes remain exclusively authoritative in Bronze.
- `quality/`: keys, deterministic duplicates, conditional domains, FK anti-joins,
  null profiles and quarantine. Intermediate frames persist with DISK_ONLY to
  bound memory usage on laptops; Spark manages temporary files on its local disk.
  Only aggregate scalar rows reach Python.
- `storage/`: full configured-scope rebuild. Event partitions are competition/season;
  small dimensions remain unpartitioned. Two output partitions for events/passes,
  one for the small tables, with Snappy compression.
- `pipeline/runner.py`: CLI, lifecycle, reports, benchmark metrics and Spark cleanup.

Teams and players can appear in many matches. Logical duplicates exclude lineage;
the lexicographically smallest source representative is retained. Conflicting
dimension attributes are reported as warnings and resolved by ordered business
attributes (ascending, nonnull before null), then lineage. This is deterministic,
not a claim about a player's latest or current attributes. Other key conflicts
block the entire publication. A player has no permanent club attribute.

The event-to-match lookup is checked for unique match IDs before the broadcast
join. Missing lookups are not silently dropped and fail quality checks. Empty
position arrays represent unused substitutes, who remain in players and lineups.
Final intervals preserve null end time and end period.

## Publication and recovery

A `.<silver-name>.lock` file enforces a single publisher. Parquet writes go to a
sibling stage directory on the same filesystem. After validation and full business
row roundtrip equality checks, the old generation is renamed to a backup, then the
stage is renamed to the public path. Rename failure restores the backup.
Exceptions remove only this run's stage and release its lock.

This is not a transactional filesystem: readers can observe a brief missing public
path between renames. No concurrent-reader snapshot isolation is promised. A
hard-killed process can leave a lock or stage. Verify its PID is no longer running
before manually removing that exact lock. The next publisher restores a backup
when the public path is missing; a backup beside an existing public path is removed.
Keep stages for diagnosis or remove explicitly after verifying the path.

The lock protects publication; concurrent ingestion/transform CLI processes are
not supported because they share a manifest/Bronze scope. Run one pipeline at a
time. Use local disks, not network shares. No unsafe append behavior is used.

Smoke outputs live under `data/smoke/<competition-season>-first-N/`, independently
of full `data/silver`. Bronze is shared, but only the selected match IDs are read.
Changing the configured competition list intentionally replaces the full output
scope. Add all desired competition-seasons before rebuilding.

## Runtime limitations

Python 3.11, Spark 3.5.x, Java 17. Windows needs matching Hadoop native helpers for
filesystem operations. This workstation uses isolated D: runtimes because C: had
zero free space. Linux/WSL2 is the preferred alternative if native Windows helpers
are unavailable. Local Spark results do not measure distributed cluster performance.
Multiline source arrays are parsed per file; extremely large individual JSON files
would require a different ingestion layout in a later phase.
