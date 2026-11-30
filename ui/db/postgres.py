import os
from typing import Sequence

try:
    import psycopg
except ImportError:
    psycopg = None

DEFAULT_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS streamlit_predictions (
    id SERIAL PRIMARY KEY,
    features DOUBLE PRECISION[] NOT NULL,
    class_id INTEGER,
    class_name TEXT,
    api_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

INSERT_PREDICTION_SQL = """
INSERT INTO streamlit_predictions (features, class_id, class_name, api_url)
VALUES (%s, %s, %s, %s);
"""


def get_database_url() -> str | None:
    url = os.getenv("DATABASE_URL")
    return url.strip() if url and url.strip() else None


def init_db(database_url: str | None = None) -> bool:
    """Create the predictions table if a Postgres URL and psycopg are available."""
    url = database_url or get_database_url()
    if not url or psycopg is None:
        return False

    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(DEFAULT_TABLE_SQL)
        conn.commit()
    return True


def log_prediction(
    features: Sequence[float],
    class_id: int | None,
    class_name: str | None,
    api_url: str | None = None,
    database_url: str | None = None,
) -> bool:
    """Insert a single prediction record into Postgres."""
    url = database_url or get_database_url()
    if not url or psycopg is None:
        return False

    normalized_features = [float(x) for x in features]
    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                INSERT_PREDICTION_SQL,
                (normalized_features, class_id, class_name, api_url),
            )
        conn.commit()
    return True