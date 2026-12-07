"""Environment-only credentials; passwords never enter pipeline reports."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine


@dataclass
class DatabaseSettings:
    host: str
    port: int
    name: str
    user: str
    password: str = field(repr=False)

    @classmethod
    def from_env(cls, api=False):
        load_dotenv()
        prefix = "API_DATABASE" if api else "DATABASE"
        user = os.environ[f"{prefix}_USER"]
        password = os.environ[f"{prefix}_PASSWORD"]
        return cls(
            os.getenv("DATABASE_HOST", "127.0.0.1"),
            int(os.getenv("DATABASE_PORT", "55432")),
            os.getenv("DATABASE_NAME", "matchforge"),
            user,
            password,
        )

    def engine(self):
        return create_engine(
            URL.create(
                "postgresql+psycopg",
                username=self.user,
                password=self.password,
                host=self.host,
                port=self.port,
                database=self.name,
            ),
            pool_size=5,
            max_overflow=5,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 10, "options": "-c statement_timeout=30000"},
            hide_parameters=True,
        )

    def jdbc(self):
        return f"jdbc:postgresql://{self.host}:{self.port}/{self.name}"

    def properties(self):
        return {
            "user": self.user,
            "password": self.password,
            "driver": "org.postgresql.Driver",
            "batchsize": "1000",
            "numPartitions": "1",
        }
