# Support Ticket System - Lakebase-Powered AI App

A modern web application for managing support tickets efficiently, built with Flask and Lakebase (Databricks-managed Postgres).

**Live App**: [https://ticketing-system-day1-7474646733108929.aws.databricksapps.com/](https://ticketing-system-day1-7474646733108929.aws.databricksapps.com/)

## What It Does

* View all support tickets, with live status and priority stats
* Open a ticket and see its full message thread
* Create a new ticket with title, priority, and creator tracking
* Add messages and comments to an existing ticket
* Update a ticket's status through its lifecycle from Open to In Progress to Resolved
* Browse recent issues via a main dashboard
* Delete a ticket with cascading removal of its associated messages
* Persist all data reliably using Lakebase managed PostgreSQL within a Databricks App

## Screenshots

Ticket Summary
![image_1786111078829.png](./image_1786111078829.png "image_1786111078829.png")

Create ticket
![image_1786111474501.png](./image_1786111474501.png "image_1786111474501.png")

Ticket details
![image_1786111552121.png](./image_1786111552121.png "image_1786111552121.png")

Delete ticket
![image_1786113029872.png](./image_1786113029872.png "image_1786113029872.png")

Lakebase - `tickets` table
![image_1786111780067.png](./image_1786111780067.png "image_1786111780067.png")

Lakebase - `ticket_messages` table
![image_1786111818003.png](./image_1786111818003.png "image_1786111818003.png")

## Architecture

- **Backend**: Flask 3.0.0
- **Database**: Lakebase (Postgres-compatible)
- **Database Driver**: psycopg2-binary 2.9.9
- **Authentication**: Native Postgres password authentication (stored in Databricks secrets)
- **Frontend**: HTML, CSS (responsive design)


* **Schema:**
* `tickets` — `ticket_id`, `title`, `status`, `priority`, `created_by`, `created_at`

* `ticket_messages` — `message_id`, `ticket_id` (FK → tickets, ON DELETE CASCADE), `message_text`, `author`, `created_at`

### Deployment
* **Platform**: Databricks Apps (serverless deployment)
* **Server**: Gunicorn WSGI server for production-grade request handling
* **Secrets Management**: Databricks Secrets for secure credential storage
* **Compute**: Medium compute size with automatic scaling

## Files

* `style.css` - Stylesheet for styling the user interface
* `base.html` - Base layout template
* `create_ticket.html` - Ticket creation form
* `index.html` - Main dashboard view
* `ticket_detail.html` - Individual ticket view
* `app.py` - Flask application core
* `app.yaml` - Databricks app config
* `lakebase.py` - Database connection helper
* `README.md` - Project documentation
* `requirements.txt` - Python package dependencies
* `schema.sql` - Database table definitions
* `setup_database.py` - Database setup script
* `setup_secrets.py` - Secret configuration script
* `uv` - Package manager executable

## Features

**Dashboard View**
* Real-time statistics showing Open, In Progress, and Resolved tickets
* Filter tickets by status and priority
* List all tickets with status and priority badges
* Display message count for each ticket
* Clean, modern, and responsive off-white interface

**Ticket Management**
* Create new tickets with title, priority (low/medium/high)
* View ticket details with all messages
* Update ticket status (Open to In Progress to Resolved)
* Delete tickets (cascades to messages)
* See who opened each ticket and when

**Message System**
* Add messages/comments to tickets
* View conversation history
* Track message authors and timestamps

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Create a Lakebase instance and a native-password role

1. In your Databricks workspace, go to **Catalog** (left sidebar) and select the **Lakebase** tab.
2. Click **Create Lakebase instance**.
   - Give it a name (e.g. `support-ticket-db`).
   - Choose the capacity/compute size appropriate for your workload.
   - Click **Create** and wait for the instance to reach **Available** state.
3. Open the newly created instance, then go to the **Roles & Databases** tab.
4. **Enable native (password) authentication** for the instance:
   - Look for **Native passwords** or **Password authentication** and enable it.
5. **Create a new role**:
   - Click **Add role** / **Create role**.
   - Choose **Password** as the authentication method (not OAuth).
   - Name the role (e.g. `ticket_app`) and let Databricks generate a password.
6. **Copy the connection URL** shown for the role. It will look like:
   ```
   postgresql://role:password@host.database.cloud.databricks.com:5432/databricks_postgres?sslmode=require
   ```
   Keep this URL for the next step.

### 3. Configure Secrets

Run the secrets setup script to securely store credentials:

```bash
python setup_secrets.py
```

This will prompt you for:
- **Flask secret key**: Choose to generate a new one or paste an existing key
- **Lakebase connection URL**: Paste the URL from step 2

The script creates two secret scopes:
- `support-ticket-app` - stores the Flask session secret
- `database` - stores the Lakebase connection URL

### 4. Initialize Database

Run the setup script to create the database tables:

```bash
python setup_database.py
```

This will:
- Connect to your Lakebase database
- Create the `tickets` table
- Create the `ticket_messages` table
- Create indexes for better performance
- Verify the setup

### 5. Start the Application

```bash
python app.py
```

The application will start on `http://localhost:8000`


## Reflections

The most challenging aspect was **handling the INSERT with RETURNING clause** in Lakebase. The query returned the new ID, but the transaction was never committed to the database.

**The Problem:**
```
1. User creates ticket → INSERT with RETURNING executes
2. App shows: "Ticket #3 created successfully!" ✓ (RETURNING gave us the ID)
3. App redirects to view ticket
4. App shows: "Ticket not found!" ✗ (transaction was never committed)
5. Database remains empty (first 3 tickets never actually saved)
```

**The Solution:**
```python
# Updated run_query() to detect write operations
sql_upper = sql.strip().upper()
if sql_upper.startswith(('INSERT', 'UPDATE', 'DELETE')):
    conn.commit()  # Commit even when using RETURNING
```

This ensures that write operations-even those with a RETURNING clause-automatically commit their transactions.

### Lakebase vs traditional analytics table

Lakebase and traditional analytics tables (like Delta Lake tables) serve fundamentally different purposes:

**Lakebase (Transactional Database)**
* **ACID Guarantees**: Full support for atomic transactions, consistency, isolation, and durability
* **Row-Level Operations**: Efficient single-row inserts, updates, and deletes with immediate consistency
* **Relational Integrity**: Foreign keys, constraints, and cascading deletes work as expected
* **Concurrent Writes**: Multiple users can write simultaneously with proper locking and isolation
* **Low Latency**: Optimized for fast individual record access (milliseconds)

**Traditional Analytics Tables (Delta Lake)**
* **Columnar Storage**: Optimized for scanning large datasets and aggregations. This is read efficient.
* **Batch-Oriented**: Best for bulk inserts and updates, not individual row operations
* **Analytics Queries**: Excellent for BI queries, aggregations, and large-scale data processing
* **Time Travel**: Built-in versioning and historical query capabilities
* **Higher Latency**: Individual row operations are slower (seconds), but huge scans are faster
* **Use Case**: Data warehousing, analytics, ML training data, reports

### Why Lakebase for this app?
A support ticket system needs instant read-after-write consistency, foreign key relationships, and sub-second response times for individual tickets. Users expect to create a ticket and see it immediately. Storing this in Delta Lake would require complex workarounds for immediate consistency and would perform poorly for single-row lookups.

However, **analytics tables complement this perfectly**: We could stream ticket data from Lakebase to Delta Lake for historical analysis, trend reporting, and ML models predicting ticket resolution times.

### What feature to add next?

1. **Search functionality** - Find tickets by keyword in title or messages. Look for similar open tickets while creating a new ticket
2. **Ticket categories/tags** - Organize tickets by type (bug, feature request, question)
3. **SLA tracking** - Flag tickets approaching or exceeding response time targets
4. **File attachments** - Allow users to upload screenshots or logs
5. **Activity timeline** - Show all changes to a ticket over time

## Troubleshooting

### Connection Issues

- Ensure you're running on Databricks compute with access to the Lakebase project
- Verify your project/branch/endpoint IDs in `app.yaml`

### Port Already in Use

- Change the port in `app.yaml` to 8000 or 8080
- Or kill the process using port 5000

### Database Not Found

- Run `python setup_database.py` first to create tables

## License

This is a demonstration project for learning purposes.
