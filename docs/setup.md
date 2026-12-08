# Setup and execution

Install Python 3.11, Java 17 and Git. Set JAVA_HOME to the Java 17 directory and put
its bin directory on PATH. Internet is needed for first dependency/source downloads.

## Windows PowerShell

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
New-Item -ItemType Directory -Force .runtime/tmp,.runtime/pip-cache | Out-Null
$env:TEMP = (Resolve-Path .runtime/tmp).Path
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = (Resolve-Path .runtime/pip-cache).Path
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt -e .
python scripts/setup_environment.py --config config/local-low-memory.yaml
python -m pitchiq.pipeline.runner run --match-limit 3
python -m pitchiq.pipeline.runner run --competition-id 43 --season-id 106
python -m pitchiq.pipeline.runner validate
python -m pitchiq.pipeline.runner status
python -m pytest -q
ruff check .
ruff format --check .
```

On the provisioned workstation, run `. ./scripts/environment.ps1` first. This sets
Java 17, .venv Python, Hadoop helpers, and D: temp/cache paths for this shell only.
This script does not install runtimes: on a fresh checkout, install Python 3.11,
Java 17 and the Windows Hadoop helpers before using it. Its managed layout expects
Java under .runtime/java/<jdk-directory> and Hadoop binaries under .runtime/hadoop/bin.
Alternatively set JAVA_HOME, HADOOP_HOME, PATH and PYSPARK_PYTHON explicitly for
your independently installed runtimes. Do not copy another checkout's .venv.
Use `--config config/local-low-memory.yaml` for pipeline and inspection commands
on this machine: it uses local[1], a 512m driver and 2 shuffle partitions, with SerialGC
and C1-only JIT compilation to reduce native-memory demand.
Run Spark jobs sequentially because Windows has limited available commit memory.
The generated `.runtime` directory is intentionally excluded from Git.
The environment probe accepts --config so it can use the same memory settings as
the pipeline; its default remains config/pipeline.yaml.

Native Windows Spark uses Hadoop 3.3.x helpers. This execution downloaded
`hadoop-3.3.5/bin/{winutils.exe,hadoop.dll}` from
[cdarlint/winutils](https://github.com/cdarlint/winutils). These are third-party
runtime binaries, not project dependencies checked into Git. Set HADOOP_HOME and
include its bin directory on PATH. For a runtime without these helpers, use WSL2.

## Linux/macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt -e .
python scripts/setup_environment.py
python -m pytest -q
python -m pitchiq.pipeline.runner run --match-limit 3
python -m pitchiq.pipeline.runner run
```

Use a Java 17 OpenJDK installation and export JAVA_HOME. On macOS a Java 17
Temurin installation can be selected with `/usr/libexec/java_home -v 17`.
On Ubuntu, install `openjdk-17-jdk` and Python 3.11 with venv support.

## WSL2 fallback

Install Ubuntu with `wsl --install -d Ubuntu-22.04`, restart if requested, and install
Python 3.11 and OpenJDK 17 inside Ubuntu. Copy/clone the project into the Linux home
filesystem; create a new Linux .venv (do not reuse Windows .venv). Follow Linux
commands above. Use Linux storage for Spark temporary and Parquet files.
On low-space Windows systems, provision the WSL distribution on a drive with enough
space using WSL export/import before downloading data. WSL was not used in this run.

## CLI and configuration

`ingest` downloads and verifies Bronze. `transform` rebuilds from verified Bronze.
`validate` checks published Silver. `run` ingests, transforms, validates and publishes.
`status` reads the last publication metadata. All support `--config`, paired
`--competition-id`/`--season-id`, `--match-limit`, `--force-refresh` and `--dry-run`.
Force refresh acts on download commands. Dry run validates runtime/config and emits
the effective configuration without downloads or Spark work.

Add competition-season pairs in `config/pipeline.yaml`. Source revision is pinned
in adjacent `data_sources.yaml`. Change that SHA explicitly to upgrade the source.
Reingest before transforming a changed revision. `local[*]`, 2g driver and 8 shuffle
partitions are defaults; smaller machines may set `local[2]` and fewer partitions.

To verify repeatability, run the full pipeline twice with unchanged configuration.
The inspection/benchmark script records logical fingerprints and cold/warm queries.
Generated data, logs, reports, runtime, environments and secrets are Git-ignored.

## Data attribution

Data source: **StatsBomb Open Data**, provided by StatsBomb/Hudl:
[official repository](https://github.com/hudl/open-data),
[license](https://github.com/hudl/open-data/blob/master/LICENSE.pdf).
Published research/analysis must credit StatsBomb and use the logo from the
[StatsBomb media pack](https://statsbomb.com/media-pack/), according to the source
README. Review the source license before any redistribution. Raw data and generated
datasets are not committed or pushed by this implementation.


## Windows troubleshooting

If PowerShell blocks the local environment script, allow local scripts for this
terminal only, then load the environment:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
. ./scripts/environment.ps1
```

Py4J connection-reset/refused messages can be secondary symptoms of a JVM crash.
Check the newest `hs_err_pid*.log` and the run report before treating this as an
HTTP problem. The 2026-12-06 recurrence exhausted native memory in C2 compilation
with the previous 768m profile. The current low-memory profile limits worker count,
heap, GC threads and JIT compilation. Previously published Silver data survives a
failed transformation. Run Spark jobs sequentially. Available Windows commit
memory can change as other applications allocate memory; a smaller profile cannot
guarantee operation when the system has no remaining commit capacity.
