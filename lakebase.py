"""
Lakebase (Databricks-managed Postgres) connection helper.

Connects using a Lakebase URL stored in Databricks secrets.
The URL format: postgresql://role:password@host:5432/databricks_postgres?sslmode=require
This uses a native Postgres role with a static, non-expiring password.
"""

import os
import base64
from contextlib import contextmanager

import psycopg2
from databricks.sdk import WorkspaceClient
from psycopg2.extras import RealDictCursor

_w = WorkspaceClient()

_SCOPE = os.environ.get("LAKEBASE_SECRET_SCOPE", "database")
_KEY = os.environ.get("LAKEBASE_SECRET_KEY", "lakebase-url")


def _lakebase_url() -> str:
    """Fetch the Lakebase connection URL from the Databricks secret scope."""
    secret = _w.secrets.get_secret(scope=_SCOPE, key=_KEY)
    url = secret.value
    
    # Try to decode as base64 if encoded
    try:
        decoded = base64.b64decode(url).decode('utf-8')
        if decoded.startswith('postgresql://'):
            return decoded
    except Exception:
        pass
    
    # Return as-is if not base64 or doesn't decode to a valid URL
    return url


@contextmanager
def get_connection():
    """Yield a raw psycopg2 connection with a RealDictCursor factory."""
    conn = psycopg2.connect(_lakebase_url(), cursor_factory=RealDictCursor)
    try:
        yield conn
    finally:
        conn.close()


def run_query(sql: str, params: tuple | dict | None = None) -> list[dict]:
    """Run a read query and return rows as list[dict].
    
    Also handles INSERT/UPDATE/DELETE with RETURNING clause by committing.
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            result = cur.fetchall()
            
            # Check if this is a write operation with RETURNING (INSERT/UPDATE/DELETE)
            # by checking if the query modifies data
            sql_upper = sql.strip().upper()
            if sql_upper.startswith(('INSERT', 'UPDATE', 'DELETE')):
                conn.commit()
            
            return result


def run_write(sql: str, params: tuple | dict | None = None) -> int:
    """Run an INSERT/UPDATE/DELETE, return affected row count."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            conn.commit()
            return cur.rowcount


def execute_script(sql_script: str) -> None:
    """Execute a multi-statement SQL script."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql_script)
            conn.commit()
