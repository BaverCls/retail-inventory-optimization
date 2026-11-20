"""Resolve the database URL from the environment or the repository's local .env."""

import os
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class DatabaseConfigurationError(RuntimeError):
    """The PostgreSQL connection is missing or misconfigured."""


def database_url() -> URL:
    value = os.environ.get("DATABASE_URL")
    if value is None:
        value = dotenv_values(ENV_FILE, interpolate=False).get("DATABASE_URL")
    if not value:
        raise DatabaseConfigurationError("Set DATABASE_URL to a PostgreSQL URL")
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise DatabaseConfigurationError("DATABASE_URL is malformed") from None
    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
    if url.drivername != "postgresql+psycopg" or not url.database:
        raise DatabaseConfigurationError("DATABASE_URL must specify a PostgreSQL database using psycopg")
    return url
