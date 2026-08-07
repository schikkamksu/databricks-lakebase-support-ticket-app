"""
One-time setup script: creates the Databricks secret scope and stores the
Flask application secret key and other sensitive credentials.

Run this locally (with the Databricks CLI configured) or from a notebook.
Never commit the resulting secret values anywhere.

Usage:
    python setup_secrets.py
"""
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import workspace
import getpass
import secrets

w = WorkspaceClient()

# Create secret scope for the support ticket app
try:
    w.secrets.create_scope(scope="support-ticket-app")
    print("✓ Created secret scope 'support-ticket-app'")
except Exception as e:
    if "already exists" in str(e):
        print("ℹ Secret scope 'support-ticket-app' already exists")
    else:
        raise

# Create secret scope for database credentials
try:
    w.secrets.create_scope(scope="database")
    print("✓ Created secret scope 'database'")
except Exception as e:
    if "already exists" in str(e):
        print("ℹ Secret scope 'database' already exists")
    else:
        raise

# Store Flask secret key
print("\n📝 Flask Secret Key Setup")
print("You can either:")
print("  1. Generate a new secure random key (recommended)")
print("  2. Paste your existing key")

choice = input("\nEnter your choice (1 or 2): ").strip()

if choice == "1":
    flask_secret = secrets.token_hex(32)
    print(f"\n🔑 Generated new secret key: {flask_secret[:16]}...")
else:
    flask_secret = getpass.getpass("\nPaste your Flask secret key: ")

w.secrets.put_secret(
    scope="support-ticket-app",
    key="flask-secret-key",
    string_value=flask_secret
)
print("✓ Stored flask-secret-key")

# Store Lakebase connection URL
print("\n📝 Lakebase Connection URL Setup")
# print("Paste your Lakebase connection URL in the format:")
# print("  postgresql://role:password@host.database.cloud.databricks.com:5432/databricks_postgres?sslmode=require")
# print("\nTo get this URL:")
# print("  1. Go to your Lakebase instance in Databricks")
# print("  2. Create a role with PASSWORD authentication (not OAuth)")
# print("  3. Copy the connection URL shown for that role")

lakebase_url = getpass.getpass("\nPaste your Lakebase URL: ")

w.secrets.put_secret(
    scope="database",
    key="lakebase-url",
    string_value=lakebase_url
)
print("✓ Stored lakebase-url")

# Set read permissions for all users
w.secrets.put_acl(
    scope="support-ticket-app",
    principal="users",
    permission=workspace.AclPermission.READ,
)
print("✓ Set READ permissions for 'support-ticket-app' scope")

w.secrets.put_acl(
    scope="database",
    principal="users",
    permission=workspace.AclPermission.READ,
)
print("✓ Set READ permissions for 'database' scope")

print("\n✅ Setup complete! Your app will now use:")
print("   - Flask secret: support-ticket-app/flask-secret-key")
print("   - Lakebase URL: database/lakebase-url")
