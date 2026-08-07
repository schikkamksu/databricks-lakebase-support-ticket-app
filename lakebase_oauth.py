"""
Lakebase OAuth Connection Helper

Uses short-lived OAuth tokens (1-hour expiry) via Databricks SDK.
SECURE: No passwords are stored. Tokens are generated dynamically.
"""

from contextlib import contextmanager
from databricks.sdk import WorkspaceClient
import psycopg2
from psycopg2.extras import RealDictCursor
import yaml
import os

# Load configuration
config_path = os.path.join(os.path.dirname(__file__), 'app.yaml')
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

PROJECT_ID = config['lakebase']['project_id']
BRANCH_ID = config['lakebase']['branch_id']
ENDPOINT_ID = config['lakebase']['endpoint_id']
DATABASE = config['lakebase']['database']

_w = WorkspaceClient()


def _get_connection_params() -> dict:
    """Generate connection parameters with OAuth token.
    
    SECURITY NOTE:
    - username: Your Databricks email (dynamically fetched each time)
    - password: OAuth token (expires in 1 hour, regenerated each connection)
    - NO credentials are stored or hard-coded
    """
    endpoint_name = f"projects/{PROJECT_ID}/branches/{BRANCH_ID}/endpoints/{ENDPOINT_ID}"
    
    # Get endpoint host
    endpoint = _w.postgres.get_endpoint(name=endpoint_name)
    host = endpoint.status.hosts.host
    
    # Get current user (Databricks email)
    username = _w.current_user.me().user_name
    
    # Generate OAuth token (expires in 1 hour) - THIS IS THE PASSWORD
    cred = _w.postgres.generate_database_credential(endpoint=endpoint_name)
    token = cred.token
    
    return {
        "host": host,
        "port": 5432,
        "database": DATABASE,
        "user": username,
        "password": token,  # OAuth token used as password
        "sslmode": "require",
    }


@contextmanager
def get_connection():
    """Yield a psycopg2 connection with RealDictCursor."""
    params = _get_connection_params()
    conn = psycopg2.connect(
        **params,
        cursor_factory=RealDictCursor
    )
    try:
        yield conn
    finally:
        conn.close()


def run_query(sql: str, params: tuple | dict | None = None) -> list[dict]:
    """Run a read query and return rows as list[dict]."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()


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
