import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://shortlink:shortlink@localhost:5433/shortlink",
)
BASE_URL = os.getenv("BASE_URL", "http://localhost:8100")
APP_VERSION = os.getenv("APP_VERSION", "dev")
