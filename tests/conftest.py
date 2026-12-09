import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://shortlink:shortlink@localhost:5433/shortlink_test",
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean_table(migrated_database):
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE links RESTART IDENTITY"))


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client
