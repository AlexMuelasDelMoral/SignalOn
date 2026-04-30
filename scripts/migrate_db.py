"""
Database migration script.

Adds as_of_date column to news_sentiment table so we can track
what date a sentiment snapshot represents.

Run once:
    python scripts/migrate_db.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from signalon.data.database import get_conn, init_db, DB_PATH


def migrate():
    print(f"Migrating database at {DB_PATH}...")
    
    init_db()
    
    with get_conn() as conn:
        # Check if column already exists
        cursor = conn.execute("PRAGMA table_info(news_sentiment)")
        columns = [row["name"] for row in cursor.fetchall()]
        
        if "as_of_date" in columns:
            print("Column 'as_of_date' already exists. Nothing to do.")
            return
        
        print("Adding 'as_of_date' column to news_sentiment table...")
        
        # Add the column with a default of the fetched_at date
        conn.execute("""
            ALTER TABLE news_sentiment 
            ADD COLUMN as_of_date TEXT
        """)
        
        # Backfill existing rows with fetched_at as the as_of_date
        conn.execute("""
            UPDATE news_sentiment 
            SET as_of_date = fetched_at 
            WHERE as_of_date IS NULL
        """)
        
        conn.commit()
        
        # Verify
        cursor = conn.execute("SELECT COUNT(*) as count FROM news_sentiment WHERE as_of_date IS NOT NULL")
        count = cursor.fetchone()["count"]
        print(f"Migration complete. Updated {count} rows.")


if __name__ == "__main__":
    migrate()