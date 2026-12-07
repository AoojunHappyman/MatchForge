"""Download pinned PostgreSQL JDBC driver and verify Maven's published SHA-1."""

import hashlib
from pathlib import Path

import requests

VERSION = "42.7.8"
URL = f"https://repo.maven.apache.org/maven2/org/postgresql/postgresql/{VERSION}/postgresql-{VERSION}.jar"


def main():
    root = Path(".runtime/jdbc")
    root.mkdir(parents=True, exist_ok=True)
    response = requests.get(URL, timeout=60)
    response.raise_for_status()
    checksum = requests.get(URL + ".sha1", timeout=30)
    checksum.raise_for_status()
    actual = hashlib.sha256(response.content).hexdigest()
    if hashlib.sha1(response.content).hexdigest() != checksum.text.strip():
        raise ValueError("JDBC checksum mismatch")
    (root / f"postgresql-{VERSION}.jar").write_bytes(response.content)
    print(f"PostgreSQL JDBC {VERSION}, sha256={actual}")


if __name__ == "__main__":
    main()
