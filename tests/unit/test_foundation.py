import hashlib
import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests
import yaml

from pitchiq.ingestion.client import StatsBombClient
from pitchiq.ingestion.downloader import preflight
from pitchiq.ingestion.manifest import Manifest, checksum
from pitchiq.pipeline.runner import scoped_config
from pitchiq.utils.config import load_config
from pitchiq.utils.logger import configure_logging, utc_now


def test_config_defaults():
    config = load_config()
    assert config["competitions"] == [{"competition_id": 43, "season_id": 106}]
    assert config["spark"]["timezone"] == "UTC"


@pytest.mark.parametrize(
    "section,key,value",
    [
        ("ingestion", "concurrency", 0),
        ("ingestion", "max_retries", -1),
        ("storage", "format", "csv"),
        ("quality", "fail_on_critical", False),
        ("spark", "shuffle_partitions", 0),
        ("storage", "bronze_path", "data/silver"),
    ],
)
def test_invalid_config(tmp_path, section, key, value):
    config = load_config()
    config[section][key] = value
    path = tmp_path / "pipeline.yaml"
    path.write_text(yaml.safe_dump(config))
    with pytest.raises(ValueError):
        load_config(path)


def test_checksum(tmp_path):
    path = tmp_path / "test.json"
    path.write_bytes(b"[]")
    assert checksum(path) == hashlib.sha256(b"[]").hexdigest()


def test_scope_isolation():
    config = load_config()
    scoped = scoped_config(config, 3)
    assert scoped["storage"]["silver_path"] != config["storage"]["silver_path"]
    assert scoped["storage"]["bronze_path"] == config["storage"]["bronze_path"]


def test_utc_timestamp():
    from datetime import datetime

    assert datetime.fromisoformat(utc_now()).utcoffset().total_seconds() == 0


@pytest.mark.parametrize("mutation", ["missing", "corrupt", "changed"])
def test_bronze_preflight(bronze, mutation):
    config, _ = bronze
    assert len(preflight(config)) == 1
    path = Path(config["storage"]["bronze_path"]) / "statsbomb/events/1.json"
    if mutation == "missing":
        path.unlink()
    else:
        path.write_text("{" if mutation == "corrupt" else "[]")
    with pytest.raises(ValueError, match="Bronze"):
        preflight(config)


def test_http_atomic_cache_force_and_failure(bronze, tmp_path):
    config, _ = bronze
    manifest = Manifest(Path(config["storage"]["metadata_path"]) / "manifest.json")
    client = StatsBombClient(config, manifest, configure_logging(str(tmp_path / "logs"), "test"))
    response = Mock(content=b'[ {"id": 1, "unknown": true} ]')
    session = Mock()
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=False)
    session.get.return_value = response
    with patch("requests.Session", return_value=session):
        path = client.download("events/99.json")
        assert path.read_bytes() == response.content
        client.download("events/99.json")
        assert session.get.call_count == 1
        client.download("events/99.json", force=True)
        assert session.get.call_count == 2
        response.raise_for_status.side_effect = requests.HTTPError("503")
        with pytest.raises(requests.HTTPError):
            client.download("events/99.json", force=True)
    entry = json.loads(manifest.path.read_text())[path.as_posix()]
    assert entry["status"] == "failed" and "503" in entry["error_message"]
    assert path.read_bytes() == b'[ {"id": 1, "unknown": true} ]'
    retry = session.mount.call_args[0][1].max_retries
    assert retry.total == 3 and retry.backoff_factor == 1


def test_invalid_http_json(bronze, tmp_path):
    config, _ = bronze
    manifest = Manifest(tmp_path / "manifest.json")
    client = StatsBombClient(config, manifest, configure_logging(str(tmp_path / "logs"), "invalid"))
    with patch("requests.Session") as session:
        session.return_value.__enter__.return_value.get.return_value.content = b"{"
        with pytest.raises(ValueError):
            client.download("events/99.json")
    assert not (Path(config["storage"]["bronze_path"]) / "statsbomb/events/99.json").exists()


def test_dead_jvm_still_produces_reports(bronze, tmp_path, monkeypatch):
    import argparse

    from pitchiq.pipeline import runner

    config, _ = bronze
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(runner, "load_config", lambda _: config)
    dead_spark = Mock()
    dead_spark.stop.side_effect = ConnectionError("JVM unavailable during cleanup")
    monkeypatch.setattr(runner, "create_spark", lambda _: dead_spark)
    monkeypatch.setattr(runner, "transform", Mock(side_effect=ConnectionError("JVM stopped")))
    args = argparse.Namespace(
        command="transform",
        config="unused",
        competition_id=None,
        season_id=None,
        match_limit=None,
        force_refresh=False,
        dry_run=False,
    )
    assert runner.execute(args) == 1
    report = json.loads(next(Path("reports/pipeline").glob("*.json")).read_text())
    assert report["status"] == "FAILED" and report["cleanup_errors"]
    quality = json.loads(next(Path("reports/data_quality").glob("*.json")).read_text())
    assert quality["status"] == "ERROR"
