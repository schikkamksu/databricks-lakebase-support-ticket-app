"""
Support Ticket Tracking System
A Flask application connected to Lakebase (Databricks-managed Postgres)

SECURITY: Uses native Postgres password authentication via Databricks secrets.
Connection URL is stored in the 'database/lakebase-url' secret.
"""

from flask import Flask, render_template, request, redirect, url_for, flash
import yaml
import os
import lakebase as db
from databricks.sdk import WorkspaceClient

# Initialize Flask app
app = Flask(__name__)

# Load configuration
config_path = os.path.join(os.path.dirname(__file__), 'app.yaml')
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Secure secret key for Flask sessions - retrieved from Databricks secrets
# Run setup_secrets.py first to store the secret key
try:
    w = WorkspaceClient()
    app.secret_key = w.secrets.get_secret(scope='support-ticket-app', key='flask-secret-key').value
except Exception as e:
    print(f"Warning: Could not retrieve secret key from Databricks: {e}")
    print("Please run setup_secrets.py first to configure secrets.")
    raise


@app.route('/')
def index():
    """Dashboard - Show ticket statistics and list all tickets."""
    try:
        # Get filter parameters
        status_filter = request.args.get('status', '')
        priority_filter = request.args.get('priority', '')
        
        # Get ticket statistics by status
        stats_query = """
            SELECT 
                status,
                COUNT(*) as count
            FROM tickets
            GROUP BY status
        """
        stats_result = db.run_query(stats_query)
        
        # Convert to dictionary
        stats = {
            'open': 0,
            'in_progress': 0,
            'resolved': 0
        }
        
        for row in stats_result:
            status_key = row['status'].lower().replace(' ', '_')
            stats[status_key] = row['count']
        
        # Build dynamic query with filters
        tickets_query = """
            SELECT 
                t.ticket_id, 
                t.title, 
                t.status, 
                t.priority, 
                t.created_by, 
                t.created_at,
                COUNT(tm.message_id) as message_count
            FROM tickets t
            LEFT JOIN ticket_messages tm ON t.ticket_id = tm.ticket_id
        """
        
        where_clauses = []
        params = []
        
        if status_filter:
            where_clauses.append("t.status = %s")
            params.append(status_filter)
        
        if priority_filter:
            where_clauses.append("t.priority = %s")
            params.append(priority_filter)
        
        if where_clauses:
            tickets_query += " WHERE " + " AND ".join(where_clauses)
        
        tickets_query += """
            GROUP BY t.ticket_id, t.title, t.status, t.priority, t.created_by, t.created_at
            ORDER BY t.created_at DESC
        """
        
        tickets = db.run_query(tickets_query, tuple(params) if params else None)
        
        return render_template('index.html', 
                             stats=stats, 
                             tickets=tickets,
                             status_filter=status_filter,
                             priority_filter=priority_filter)
    
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'error')
        return render_template('index.html', 
                             stats={'open': 0, 'in_progress': 0, 'resolved': 0}, 
                             tickets=[],
                             status_filter='',
                             priority_filter='')


@app.route('/ticket/create', methods=['GET', 'POST'])
def create_ticket():
    """Create a new ticket."""
    if request.method == 'POST':
        title = request.form.get('title')
        priority = request.form.get('priority')
        created_by = request.form.get('created_by')
        
        # Validate inputs
        if not title or not priority or not created_by:
            flash('All fields are required!', 'error')
            return redirect(url_for('create_ticket'))
        
        if priority not in ['low', 'medium', 'high']:
            flash('Invalid priority value!', 'error')
            return redirect(url_for('create_ticket'))
        
        try:
            # Insert new ticket (status defaults to 'Open')
            insert_query = """
                INSERT INTO tickets (title, status, priority, created_by)
                VALUES (%s, %s, %s, %s)
                RETURNING ticket_id
            """
            result = db.run_query(insert_query, (title, 'Open', priority, created_by))
            ticket_id = result[0]['ticket_id']
            
            flash(f'Ticket #{ticket_id} created successfully!', 'success')
            return redirect(url_for('ticket_detail', ticket_id=ticket_id))
        
        except Exception as e:
            flash(f'Error creating ticket: {str(e)}', 'error')
            return redirect(url_for('create_ticket'))
    
    return render_template('create_ticket.html')


@app.route('/ticket/<int:ticket_id>')
def ticket_detail(ticket_id):
    """View ticket details and messages."""
    try:
        # Get ticket details
        ticket_query = """
            SELECT ticket_id, title, status, priority, created_by, created_at
            FROM tickets
            WHERE ticket_id = %s
        """
        ticket_result = db.run_query(ticket_query, (ticket_id,))
        
        if not ticket_result:
            flash('Ticket not found!', 'error')
            return redirect(url_for('index'))
        
        ticket = ticket_result[0]
        
        # Get all messages for this ticket
        messages_query = """
            SELECT message_id, message_text, author, created_at
            FROM ticket_messages
            WHERE ticket_id = %s
            ORDER BY created_at ASC
        """
        messages = db.run_query(messages_query, (ticket_id,))
        
        return render_template('ticket_detail.html', ticket=ticket, messages=messages)
    
    except Exception as e:
        flash(f'Error loading ticket: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/ticket/<int:ticket_id>/message', methods=['POST'])
def add_message(ticket_id):
    """Add a message to a ticket."""
    message_text = request.form.get('message_text')
    author = request.form.get('author')
    
    # Validate inputs
    if not message_text or not author:
        flash('Message and email are required!', 'error')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))
    
    try:
        # Insert message
        insert_query = """
            INSERT INTO ticket_messages (ticket_id, message_text, author)
            VALUES (%s, %s, %s)
        """
        db.run_write(insert_query, (ticket_id, message_text, author))
        
        flash('Message added successfully!', 'success')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))
    
    except Exception as e:
        flash(f'Error adding message: {str(e)}', 'error')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))


@app.route('/ticket/<int:ticket_id>/update-status', methods=['POST'])
def update_ticket_status(ticket_id):
    """Update ticket status."""
    new_status = request.form.get('status')
    
    # Validate status
    if new_status not in ['Open', 'In Progress', 'Resolved']:
        flash('Invalid status value!', 'error')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))
    
    try:
        # Update ticket status
        update_query = """
            UPDATE tickets
            SET status = %s
            WHERE ticket_id = %s
        """
        db.run_write(update_query, (new_status, ticket_id))
        
        flash(f'Ticket status updated to "{new_status}"!', 'success')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))
    
    except Exception as e:
        flash(f'Error updating status: {str(e)}', 'error')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))


@app.route('/ticket/<int:ticket_id>/delete', methods=['POST'])
def delete_ticket(ticket_id):
    """Delete a ticket (and all its messages via CASCADE)."""
    try:
        # Delete ticket (messages will be deleted automatically via CASCADE)
        delete_query = "DELETE FROM tickets WHERE ticket_id = %s"
        db.run_write(delete_query, (ticket_id,))
        
        flash(f'Ticket #{ticket_id} deleted successfully!', 'success')
        return redirect(url_for('index'))
    
    except Exception as e:
        flash(f'Error deleting ticket: {str(e)}', 'error')
        return redirect(url_for('ticket_detail', ticket_id=ticket_id))


if __name__ == '__main__':
    port = int(os.environ.get('DATABRICKS_APP_PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=False)
    
    # print(f"Starting Support Ticket System on {host}:{port}")
    # print(f"Dashboard: http://localhost:{port}/")
    # print("\n🔒 Security: Using password auth via Databricks secrets")
    
