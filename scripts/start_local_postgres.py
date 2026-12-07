"""Initialize an isolated Windows PostgreSQL cluster; never touches existing clusters."""

import secrets
import shutil
import subprocess
from pathlib import Path

from dotenv import dotenv_values


def main():
    root = Path(__file__).resolve().parents[1]
    env_file = root / ".env"
    if not env_file.exists():
        template = (root / ".env.example").read_text()
        template = template.replace(
            "replace-with-local-generated-secret", secrets.token_urlsafe(32)
        )
        template = template.replace(
            "replace-with-different-local-generated-secret", secrets.token_urlsafe(32)
        )
        env_file.write_text(template, encoding="utf-8")
    values = dotenv_values(env_file)
    binary = shutil.which("pg_ctl")
    if not binary:
        raise RuntimeError("Install PostgreSQL binaries and add bin to PATH")
    bin_dir = Path(binary).parent
    cluster = root / ".runtime" / "postgres"
    if not cluster.exists():
        password_file = root / ".runtime" / "pg-init-password"
        password_file.write_text(values["DATABASE_PASSWORD"], encoding="utf-8")
        try:
            subprocess.run(
                [
                    str(bin_dir / "initdb.exe"),
                    "-D",
                    str(cluster),
                    "-U",
                    values["DATABASE_USER"],
                    "--pwfile",
                    str(password_file),
                    "--auth=scram-sha-256",
                    "--encoding=UTF8",
                    "--locale=C",
                ],
                check=True,
            )
        finally:
            password_file.unlink(missing_ok=True)
        with (cluster / "postgresql.conf").open("a") as f:
            f.write("\nlisten_addresses='127.0.0.1'\nport=" + values["DATABASE_PORT"] + "\n")
    status = subprocess.run([binary, "-D", str(cluster), "status"], capture_output=True)
    if status.returncode:
        subprocess.run(
            [
                binary,
                "-D",
                str(cluster),
                "-l",
                str(root / ".runtime" / "postgres.log"),
                "-w",
                "start",
            ],
            check=True,
        )
    import psycopg
    from psycopg import sql

    with psycopg.connect(
        host=values["DATABASE_HOST"],
        port=values["DATABASE_PORT"],
        user=values["DATABASE_USER"],
        password=values["DATABASE_PASSWORD"],
        dbname="postgres",
        autocommit=True,
    ) as conn:
        name = values["DATABASE_NAME"]
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    print("Isolated local PostgreSQL ready on loopback")


if __name__ == "__main__":
    main()
