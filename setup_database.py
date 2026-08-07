#!/usr/bin/env python3
"""
Database Setup Script

Runs the schema.sql file to create tables in Lakebase.
Run this once before starting the application for the first time.
"""

import os
import lakebase_oauth as db

def setup_database():
    """Execute the schema.sql file to create database tables."""
    print("Setting up database...")
    print("=" * 60)
    
    # Read schema file
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    
    try:
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        print(f"Reading schema from: {schema_path}")
        print("Executing SQL...")
        
        # Execute schema
        db.execute_script(schema_sql)
        
        print("\n✓ Database setup completed successfully!")
        print("\nVerifying tables...")
        
        # Verify tables were created
        verify_query = """
            SELECT table_name, 
                   (SELECT COUNT(*) 
                    FROM information_schema.columns c 
                    WHERE c.table_name = t.table_name 
                      AND c.table_schema = 'public') as column_count
            FROM information_schema.tables t
            WHERE table_schema = 'public' 
              AND table_name IN ('tickets', 'ticket_messages')
            ORDER BY table_name;
        """
        
        tables = db.run_query(verify_query)
        
        if tables:
            print("\nCreated tables:")
            for table in tables:
                print(f"  ✓ {table['table_name']} ({table['column_count']} columns)")
        else:
            print("\n⚠ Warning: Could not verify table creation")
        
        print("\n" + "=" * 60)
        print("Database is ready! You can now run the application.")
        print("Run: python app.py")
        
    except FileNotFoundError:
        print(f"Error: schema.sql not found at {schema_path}")
        print("Make sure you're running this script from the project directory.")
        return False
    
    except Exception as e:
        print(f"\nError during setup: {str(e)}")
        return False
    
    return True


if __name__ == '__main__':
    success = setup_database()
    exit(0 if success else 1)