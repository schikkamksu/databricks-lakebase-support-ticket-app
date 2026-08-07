# 🎫 Support Ticket Tracking System

A modern web application for managing support tickets, built with Flask and Lakebase (Databricks-managed Postgres).

## Features

✨ **Dashboard View**
- Real-time statistics showing Open, In Progress, and Resolved tickets
- List all tickets with status and priority badges
- Clean, modern, and responsive UI

🎫 **Ticket Management**
- Create new tickets with title, priority (low/medium/high)
- View ticket details with all messages
- Update ticket status (Open → In Progress → Resolved)
- Delete tickets (cascades to messages)

💬 **Message System**
- Add messages/comments to tickets
- View conversation history
- Track message authors and timestamps

## Project Structure

```
ticket-system-day1/
├── app.py                      # Main Flask application
├── lakebase_oauth.py           # Database connection helper
├── setup_database.py           # Database initialization script
├── requirements.txt            # Python dependencies
├── app.yaml                   # Configuration file
├── schema.sql                 # Database schema
├── README.md                  # This file
├── static/
│   └── css/
│       └── style.css          # Application styles
└── templates/
    ├── base.html              # Base template
    ├── index.html             # Dashboard
    ├── create_ticket.html     # Create ticket form
    └── ticket_detail.html     # Ticket detail view
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Database

The `app.yaml` file is already configured for your Lakebase project:

```yaml
lakebase:
  project_id: 'ticketing-system-day1'
  branch_id: 'production'
  endpoint_id: 'primary'
  database: 'databricks-postgres'
```

### 3. Initialize Database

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

### 4. Start the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

## Database Schema

### tickets table

| Column      | Type      | Description                           |
|-------------|-----------|---------------------------------------|
| ticket_id   | SERIAL    | Primary key (auto-generated)          |
| title       | TEXT      | Ticket title                          |
| status      | TEXT      | Status (Open, In Progress, Resolved)  |
| priority    | TEXT      | Priority (low, medium, high)          |
| created_by  | TEXT      | Creator's email                       |
| created_at  | TIMESTAMP | Creation timestamp                    |

### ticket_messages table

| Column        | Type      | Description                      |
|---------------|-----------|----------------------------------|
| message_id    | SERIAL    | Primary key (auto-generated)     |
| ticket_id     | INT       | Foreign key to tickets table     |
| message_text  | TEXT      | Message content                  |
| author        | TEXT      | Author's email                   |
| created_at    | TIMESTAMP | Message timestamp                |

## Usage

### Creating a Ticket

1. Click "Create Ticket" in the navigation
2. Enter ticket title
3. Select priority (low/medium/high)
4. Enter your email address
5. Click "Create Ticket"

### Viewing Tickets

- The dashboard shows all tickets with their current status and priority
- Click on any ticket title to view details

### Adding Messages

1. Open a ticket
2. Scroll to "Add Message" section
3. Enter your message
4. Enter your email address
5. Click "Add Message"

### Updating Ticket Status

1. Open a ticket
2. Use the "Change Status" dropdown
3. Select new status (automatically saves)

### Deleting a Ticket

1. Open a ticket
2. Click "Delete Ticket" button
3. Confirm deletion (this will also delete all messages)

## Technology Stack

- **Backend**: Flask 3.0.0
- **Database**: Lakebase (Postgres-compatible)
- **Database Driver**: psycopg2-binary 2.9.9
- **Authentication**: Databricks SDK with OAuth tokens
- **Frontend**: HTML, CSS (responsive design)

## Configuration

### Changing Port

Edit `app.yaml` to change the server port:

```yaml
server:
  host: '0.0.0.0'
  port: 8000  # Change to your preferred port
  debug: true
```

### Security Note

⚠️ The current `app.secret_key` in `app.py` should be changed for production:

```python
app.secret_key = 'your-secret-key-change-in-production'
```

Generate a secure key:

```python
import secrets
print(secrets.token_hex(32))
```

## Troubleshooting

### Connection Issues

- Ensure you're running on Databricks compute with access to the Lakebase project
- Verify your project/branch/endpoint IDs in `app.yaml`

### Port Already in Use

- Change the port in `app.yaml` to 8000 or 8080
- Or kill the process using port 5000

### Database Not Found

- Run `python setup_database.py` first to create tables

## Future Enhancements

Potential features to add:
- User authentication and sessions
- Ticket assignment to team members
- Email notifications
- File attachments
- Search and filtering
- Ticket categories/tags
- Activity timeline
- Export to CSV/PDF

## License

This is a demonstration project for learning purposes.