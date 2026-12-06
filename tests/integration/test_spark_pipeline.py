import json
from pathlib import Path

import pytest
from pyspark.sql import functions as F

from pitchiq.processing.tables import SourceSchemaError, read_source, transform, with_match_id
from pitchiq.quality.validators import QualityGate
from pitchiq.schemas import CONTRACTS, EVENTS, columns
from pitchiq.storage.parquet_writer import Publication, verify_roundtrip


def test_complete_bronze_silver_smoke_and_idempotency(spark, bronze, tmp_path):
    config, scope = bronze
    tables = transform(spark, config, scope)
    gate = QualityGate("fixture-smoke", tmp_path / "quarantine")
    try:
        clean = gate.validate(tables)
        assert gate.report["status"] == "PASS"
        assert set(clean) == set(CONTRACTS)
        assert clean["players"].count() == 3
        assert clean["player_positions"].count() == 3
        assert clean["events"].filter("player_id IS NULL AND location_x IS NULL").count() == 1
        assert clean["events"].select("match_id").first()[0] == 1
        assert clean["matches"].select("match_date").first()[0].isoformat() == "2022-11-20"
        assert clean["matches"].select("stadium_name").first()[0] is None
        assert clean["passes"].filter("is_completed").count() == 1
        assert clean["shots"].select("xg", "is_goal").first() == (0.25, True)
        target = tmp_path / "published"
        for run in ("first", "repeat"):
            with Publication(target, run) as publication:
                publication.write(clean)
                verify_roundtrip(clean, publication.read(spark))
                publication.publish({"run_id": run})
        assert json.loads((target / "_publication.json").read_text())["run_id"] == "repeat"
        for name in CONTRACTS:
            actual = spark.read.parquet((target / name).as_posix())
            assert actual.select(*columns(name)).distinct().count() == clean[name].count()
    finally:
        gate.close()


@pytest.mark.parametrize(
    "field,value,rule",
    [
        ("event_id", None, "null_primary_key"),
        ("location_x", 121.0, "invalid_location_x"),
        ("second", 60, "invalid_second"),
        ("minute", -1, "negative_minute"),
        ("event_timestamp", "bad", "invalid_timestamp"),
    ],
)
def test_domain_quarantine(spark, bronze, tmp_path, field, value, rule):
    config, scope = bronze
    events = transform(spark, config, scope)["events"]
    dtype = dict(events.dtypes)[field]
    events = events.withColumn(field, F.lit(value).cast(dtype))
    gate = QualityGate(rule, tmp_path)
    try:
        gate.prepare("events", events)
        assert any(r["rule"] == rule for r in gate.report["failed_rules"])
        quarantined = spark.read.parquet((tmp_path / rule / "events" / rule).as_posix())
        assert (
            quarantined.filter("original_record IS NOT NULL AND source_file IS NOT NULL").count()
            == 4
        )
        assert "detected_at" in quarantined.columns
    finally:
        gate.close()


def test_duplicate_and_conflicting_keys(spark, bronze, tmp_path):
    config, scope = bronze
    events = transform(spark, config, scope)["events"]
    gate = QualityGate("duplicates", tmp_path)
    try:
        gate.prepare("events", events.unionByName(events))
        assert gate.report["tables"]["events"]["exact_duplicate_records"] == 4
        changed = events.withColumn("minute", F.lit(99))
        gate.prepare("events", events.unionByName(changed))
        assert gate.report["tables"]["events"]["conflicting_duplicate_records"] == 8
    finally:
        gate.close()


def test_explicit_schema_drift_and_unknown_fields(spark, tmp_path):
    path = tmp_path / "123.json"
    path.write_text('[{"id":"x","future_field":{"value":1}}]')
    frame = with_match_id(read_source(spark, [path], EVENTS))
    assert frame.first()["match_id"] == 123
    assert "future_field" in frame.first()["original_record"]
    path2 = tmp_path / "124.json"
    path2.write_text('[{"id":"x","index":{"incompatible":1}}]')
    with pytest.raises(SourceSchemaError) as failure:
        read_source(spark, [path2], EVENTS).collect()
    gate = QualityGate("schema", tmp_path / "quarantine")
    assert gate.reject("source", failure.value.invalid, "source_schema") == 1
    quarantined = spark.read.parquet(
        (tmp_path / "quarantine/schema/source/source_schema").as_posix()
    )
    assert "incompatible" in quarantined.first()["original_record"]


def test_fk_failure_preserves_publication(spark, bronze, tmp_path):
    config, scope = bronze
    target = tmp_path / "published"
    target.mkdir()
    (target / "sentinel").write_text("valid previous generation")
    tables = transform(spark, config, scope)
    tables["events"] = tables["events"].withColumn("team_id", F.lit(999))
    gate = QualityGate("broken-fk", tmp_path / "quarantine")
    try:
        gate.validate(tables)
        assert gate.report["status"] == "FAIL"
        assert any(r["invalid_records"] for r in gate.report["referential_integrity"])
        assert (target / "sentinel").read_text() == "valid previous generation"
    finally:
        gate.close()


def test_publication_exception_and_lock(tmp_path):
    target = tmp_path / "silver"
    target.mkdir()
    (target / "old").write_text("valid")
    with pytest.raises(RuntimeError, match="test failure"):
        with Publication(target, "bad"):
            with pytest.raises(RuntimeError, match="lock exists"):
                with Publication(target, "concurrent"):
                    pass
            raise RuntimeError("test failure")
    assert (target / "old").read_text() == "valid"
    assert not list(tmp_path.glob("*.lock"))


def test_runner_critical_failure_exit_report_and_previous_output(
    spark, bronze, tmp_path, monkeypatch
):
    import argparse
    import hashlib

    from pitchiq.pipeline import runner
    from pitchiq.utils.logger import write_json

    config, _ = bronze
    path = Path(config["storage"]["bronze_path"]) / "statsbomb/events/1.json"
    records = json.loads(path.read_text())
    records[1]["location"] = [121.0, 40.0]
    write_json(path, records)
    manifest_path = Path(config["storage"]["metadata_path"]) / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest[path.as_posix()].update(
        checksum=hashlib.sha256(path.read_bytes()).hexdigest(), file_size=path.stat().st_size
    )
    write_json(manifest_path, manifest)
    target = Path(config["storage"]["silver_path"])
    target.mkdir()
    (target / "previous-generation").write_text("valid")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(runner, "load_config", lambda _: config)
    monkeypatch.setattr(runner, "create_spark", lambda _: spark)
    monkeypatch.setattr(spark, "stop", lambda: None)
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
    assert (target / "previous-generation").read_text() == "valid"
    quality = json.loads(next(Path("reports/data_quality").glob("*.json")).read_text())
    assert quality["status"] == "FAIL"
    assert list(Path(config["storage"]["quarantine_path"]).rglob("*.parquet"))


def test_shot_non_goal_and_xg_range(spark, bronze, tmp_path):
    from pitchiq.processing.tables import event_tables

    config, scope = bronze
    path = Path(config["storage"]["bronze_path"]) / "statsbomb/events/1.json"
    records = json.loads(path.read_text())
    records[2]["shot"]["outcome"] = {"id": 96, "name": "Blocked"}
    records[2]["shot"]["statsbomb_xg"] = 1.1
    path.write_text(json.dumps(records))
    raw = with_match_id(read_source(spark, [path], EVENTS))
    raw = raw.withColumn("competition_id", F.lit(43)).withColumn("season_id", F.lit(106))
    shot = event_tables(raw)["shots"]
    assert shot.select("is_goal").first()[0] is False
    gate = QualityGate("xg", tmp_path / "quarantine")
    try:
        gate.prepare("shots", shot)
        assert any(rule["rule"] == "invalid_xg" for rule in gate.report["failed_rules"])
    finally:
        gate.close()


def test_publication_rename_rollback_and_recovery(tmp_path, monkeypatch):
    import os

    from pitchiq.storage import parquet_writer

    target = tmp_path / "silver"
    target.mkdir()
    (target / "old").write_text("valid")
    real_replace = os.replace
    with Publication(target, "rename-failure") as publication:

        def fail_stage(source, destination):
            if source == publication.stage:
                raise OSError("simulated rename failure")
            return real_replace(source, destination)

        monkeypatch.setattr(parquet_writer.os, "replace", fail_stage)
        with pytest.raises(OSError, match="rename failure"):
            publication.publish({"run_id": "failed"})
    assert (target / "old").read_text() == "valid"
    monkeypatch.setattr(parquet_writer.os, "replace", real_replace)
    backup = target.with_name(".silver.backup")
    real_replace(target, backup)
    with Publication(target, "recover"):
        assert (target / "old").read_text() == "valid"
