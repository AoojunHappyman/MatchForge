import copy
import hashlib
import json
import os
from pathlib import Path

import pytest

from pitchiq.utils.config import load_config
from pitchiq.utils.logger import write_json
from pitchiq.utils.spark_session import create_spark


@pytest.fixture(scope="session")
def spark():
    config = load_config(os.getenv("PITCHIQ_TEST_CONFIG", "config/pipeline.yaml"))
    if os.getenv("MATCHFORGE_TEST_DATABASE") == "1":
        config["spark"]["jars"] = (
            Path(os.getenv("JDBC_JAR", ".runtime/jdbc/postgresql-42.7.8.jar")).resolve().as_uri()
        )
    if not os.getenv("PITCHIQ_TEST_CONFIG"):
        config["spark"].update(
            master="local[2]",
            shuffle_partitions=2,
            driver_memory="768m",
            driver_java_options="-XX:ActiveProcessorCount=2 -XX:ReservedCodeCacheSize=128m",
        )
    session = create_spark(config)
    yield session
    session.stop()


@pytest.fixture
def bronze(tmp_path):
    config = copy.deepcopy(load_config())
    for key in ("bronze_path", "silver_path", "quarantine_path", "metadata_path"):
        config["storage"][key] = str(tmp_path / key)
    config["spark"].update(master="local[2]", shuffle_partitions=2)
    fixture = json.loads((Path(__file__).parent / "fixtures/source.json").read_text())
    manifest = {}
    for name, records in fixture.items():
        path = Path(config["storage"]["bronze_path"]) / "statsbomb" / name
        write_json(path, records)
        manifest[path.as_posix()] = {
            "source": "statsbomb",
            "source_revision": config["source"]["revision"],
            "checksum": hashlib.sha256(path.read_bytes()).hexdigest(),
            "file_size": path.stat().st_size,
            "status": "success",
        }
    write_json(Path(config["storage"]["metadata_path"]) / "manifest.json", manifest)
    return config, fixture["matches/43/106.json"]
