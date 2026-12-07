"""Small configurable local Spark factory, with strict runtime checks."""

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from pyspark.sql import SparkSession


def validate_runtime() -> dict[str, str]:
    if sys.version_info[:2] != (3, 11):
        raise RuntimeError("Python 3.11 is required")
    java = str(Path(os.environ["JAVA_HOME"]) / "bin" / "java") if os.getenv("JAVA_HOME") else "java"
    result = subprocess.run([java, "-version"], capture_output=True, text=True, check=True)
    version = result.stderr + result.stdout
    if not re.search(r'version "17[.\"]', version):
        raise RuntimeError(f"Java 17 is required; found {version.strip()}")
    return {"python": sys.version.split()[0], "java": version.splitlines()[0]}


def create_spark(config: dict[str, Any]) -> SparkSession:
    validate_runtime()
    settings = config["spark"]
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    builder = (
        SparkSession.builder.appName(config["project"]["name"])
        .master(settings["master"])
        .config("spark.driver.memory", settings["driver_memory"])
        .config("spark.sql.shuffle.partitions", settings["shuffle_partitions"])
        .config("spark.sql.adaptive.enabled", str(settings["adaptive_execution"]).lower())
        .config("spark.sql.session.timeZone", settings["timezone"])
        .config("spark.ui.enabled", "false")
    )
    if settings.get("local_dir"):
        builder = builder.config("spark.local.dir", settings["local_dir"])
    if settings.get("jars"):
        builder = builder.config("spark.jars", settings["jars"])
    if settings.get("driver_java_options"):
        builder = builder.config("spark.driver.extraJavaOptions", settings["driver_java_options"])
    spark = builder.getOrCreate()
    if not spark.version.startswith("3.5."):
        spark.stop()
        raise RuntimeError("Spark 3.5.x is required")
    spark.sparkContext.setLogLevel(settings.get("log_level", "WARN"))
    return spark
