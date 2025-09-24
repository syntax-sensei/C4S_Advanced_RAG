import sqlite3
import json
from pathlib import Path

def load_normalized_entities():
    """Load the normalized entities from JSON file"""
    json_path = Path(__file__).parent.parent / "ner" / "normalized_entities_merged.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def validate_source_ids(cursor, source_ids):
    """Validate that source IDs exist in sources table"""
    valid_source_ids = []
    for source_id in source_ids:
        result = cursor.execute("SELECT id FROM sources WHERE id = ?", (source_id,)).fetchone()
        if result:
            valid_source_ids.append(source_id)
        else:
            print(f"Warning: Source ID {source_id} not found in sources table")
    return valid_source_ids

def insert_events_data():
    """Insert events data from JSON into database"""
    
    # Load the JSON data
    print("Loading normalized entities JSON...")
    data = load_normalized_entities()
    events_data = data.get('events', [])
    
    print(f"Found {len(events_data)} events in JSON")
    
    # Connect to database
    conn = sqlite3.connect('backend/db/entities.db')
    c = conn.cursor()
    
    try:
        # Create junction table if it doesn't exist
        c.execute("""
            CREATE TABLE IF NOT EXISTS event_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                source_id INTEGER NOT NULL,
                FOREIGN KEY (event_id) REFERENCES events (id),
                FOREIGN KEY (source_id) REFERENCES sources (id),
                UNIQUE(event_id, source_id)
            )
        """)
        
        inserted_events = 0
        inserted_associations = 0
        skipped_count = 0
        
        for event_data in events_data:
            event_name = event_data.get('text', '').strip()
            source_ids = event_data.get('source_ids', [])
            
            if not event_name:
                print(f"Skipping event with empty name: {event_data}")
                skipped_count += 1
                continue
            
            # Validate source IDs
            valid_source_ids = validate_source_ids(c, source_ids)
            
            if not valid_source_ids:
                print(f"Skipping event '{event_name}' - no valid source IDs")
                skipped_count += 1
                continue
            
            # Check if event already exists (one record per event name)
            existing_event = c.execute(
                "SELECT id FROM events WHERE name = ?",
                (event_name,)
            ).fetchone()
            
            if existing_event:
                event_id = existing_event[0]
                print(f"Event '{event_name}' already exists (ID: {event_id})")
            else:
                # Insert new event (use the first source_id for the main table)
                primary_source_id = valid_source_ids[0]
                c.execute(
                    "INSERT INTO events (name, source_id) VALUES (?, ?)",
                    (event_name, primary_source_id)
                )
                event_id = c.lastrowid
                inserted_events += 1
                print(f"Inserted new event: '{event_name}' (ID: {event_id})")
            
            # Now handle source associations
            for source_id in valid_source_ids:
                # Check if this association already exists
                existing_assoc = c.execute(
                    "SELECT 1 FROM event_sources WHERE event_id = ? AND source_id = ?",
                    (event_id, source_id)
                ).fetchone()
                
                if not existing_assoc:
                    c.execute(
                        "INSERT OR IGNORE INTO event_sources (event_id, source_id) VALUES (?, ?)",
                        (event_id, source_id)
                    )
                    inserted_associations += 1
                    print(f"  Associated with source {source_id}")
        
        # Commit changes
        conn.commit()
        
        print(f"\n=== SUMMARY ===")
        print(f"Total events processed: {len(events_data)}")
        print(f"New events inserted: {inserted_events}")
        print(f"Source associations created: {inserted_associations}")
        print(f"Skipped: {skipped_count}")
        
        # Show final count
        final_count = c.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        assoc_count = c.execute("SELECT COUNT(*) FROM event_sources").fetchone()[0]
        print(f"Total events in database: {final_count}")
        print(f"Total source associations: {assoc_count}")
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    insert_events_data()
