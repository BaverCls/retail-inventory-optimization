import pytest

from app.core.config import DatabaseConfigurationError, database_url


def test_normalizes_postgresql_url_loaded_from_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DATABASE_URL=postgresql://user:fake%40password@localhost:5432/postgres?sslmode=require\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("app.core.config.ENV_FILE", env_file)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    url = database_url()
    assert url.drivername == "postgresql+psycopg"
    assert (url.host, url.port, url.database) == ("localhost", 5432, "postgres")
    assert url.password == "fake@password"
    assert url.query["sslmode"] == "require"


@pytest.mark.parametrize("value", ["sqlite:///example.db", "postgresql://localhost"])
def test_rejects_non_postgresql_or_missing_database(value, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", value)
    with pytest.raises(DatabaseConfigurationError):
        database_url()
