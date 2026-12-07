import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class APISettings:
    host: str
    port: int
    cors_origins: list[str]

    @classmethod
    def from_env(cls):
        load_dotenv()
        origins = [s.strip() for s in os.getenv("CORS_ORIGINS", "").split(",") if s.strip()]
        if "*" in origins:
            raise ValueError("CORS origins must be explicit")
        return cls(os.getenv("API_HOST", "127.0.0.1"), int(os.getenv("API_PORT", "8000")), origins)
