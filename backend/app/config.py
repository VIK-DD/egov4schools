"""Settings from the environment. Locally they come from the repo-root .env, shared with Compose."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

_RADACINA = Path(__file__).resolve().parents[2]
_ENV = _RADACINA / ".env"


class Setari(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV, extra="ignore")

    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_db: str = "egov4schools"
    postgres_user: str = "egov"
    postgres_password: SecretStr

    # The one origin allowed to send requests that change something (the admin panel's address).
    origine_permisa: str = "http://localhost:5173"
    # Off only for plain-http development; browsers drop Secure cookies outside https.
    cookie_secure: bool = True
    # Uploaded reports. Must stay outside every directory the web server serves.
    director_documente: Path = _RADACINA / "var" / "documente"
    # Published snapshots: versiuni/v{N}/ plus the `curent` link the web server serves at /data/.
    director_publicare: Path = _RADACINA / "var" / "publicat"
    # Each report is read in a child process with these limits, so a hostile PDF cannot take
    # the API down with it. Off only in tests, which need the extraction inside their transaction.
    extragere_izolata: bool = True
    # Zero stops every extraction at once; a negative memory limit is rejected by setrlimit and
    # so silently means no limit at all.
    extragere_timp_s: int = Field(120, gt=0)
    extragere_memorie_mb: int = Field(1024, gt=0)

    @field_validator("origine_permisa")
    @classmethod
    def _fara_bara_finala(cls, valoare: str) -> str:
        # Browsers send Origin without a trailing slash; "https://site.md/" would refuse every write.
        return valoare.strip().rstrip("/")

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def setari() -> Setari:
    return Setari()
