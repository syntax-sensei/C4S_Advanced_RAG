import sqlite3
import json
from pathlib import Path

def load_normalized_entities():
    """Load the normalized entities from JSON file"""
    json_path = Path(__file__).parent.parent / "ner" / "normalized_entities_merged.json"
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_company_id(cursor, company_name):
    """Get existing company ID, raise error if doesn't exist"""
    # First try to find existing company (handle potential whitespace issues)
    result = cursor.execute(
        "SELECT id FROM companies WHERE TRIM(LOWER(name)) = TRIM(LOWER(?))", 
        (company_name,)
    ).fetchone()
    ).fetchone()
    
    if result:
        return result[0]
    
    # If not found, raise an error instead of creating
    raise ValueError(f"Company '{company_name}' not found in database. Please use an existing company.")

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

def insert_divisions_data():
    """Insert divisions data from JSON into database"""
    
    # Load the JSON data
    print("Loading normalized entities JSON...")
    data = load_normalized_entities()
    divisions_data = data.get('divisions', [])
    
    print(f"Found {len(divisions_data)} divisions in JSON")
    
    # Connect to database
    conn = sqlite3.connect('backend/db/entities.db')
    c = conn.cursor()
    
    try:
        # Create junction table if it doesn't exist
        c.execute("""
            CREATE TABLE IF NOT EXISTS division_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                division_id INTEGER NOT NULL,
                source_id INTEGER NOT NULL,
                FOREIGN KEY (division_id) REFERENCES divisions (id),
                FOREIGN KEY (source_id) REFERENCES sources (id),
                UNIQUE(division_id, source_id)
            )
        """)
        
        # Use existing Motherson company
        company_id = get_company_id(c, "Motherson")
        
        inserted_divisions = 0
        inserted_associations = 0
        skipped_count = 0
        
        for division_data in divisions_data:
            division_name = division_data.get('text', '').strip()
            source_ids = division_data.get('source_ids', [])
            
            if not division_name:
                print(f"Skipping division with empty name: {division_data}")
                skipped_count += 1
                continue
            
            # Validate source IDs
            valid_source_ids = validate_source_ids(c, source_ids)
            
            if not valid_source_ids:
                print(f"Skipping division '{division_name}' - no valid source IDs")
                skipped_count += 1
                continue
            
            # Check if division already exists (one record per division)
            existing_division = c.execute(
                "SELECT id FROM divisions WHERE name = ? AND company_id = ?",
                (division_name, company_id)
            ).fetchone()
            
            if existing_division:
                division_id = existing_division[0]
                print(f"Division '{division_name}' already exists (ID: {division_id})")
            else:
                # Insert new division (without source_id in main table)
                c.execute(
                    "INSERT INTO divisions (name, company_id) VALUES (?, ?)",
                    (division_name, company_id)
                )
                division_id = c.lastrowid
                inserted_divisions += 1
                print(f"Inserted new division: '{division_name}' (ID: {division_id})")
            
            # Now handle source associations
            for source_id in valid_source_ids:
                # Check if this association already exists
                existing_assoc = c.execute(
                    "SELECT 1 FROM division_sources WHERE division_id = ? AND source_id = ?",
                    (division_id, source_id)
                ).fetchone()
                
                if not existing_assoc:
                    c.execute(
                        "INSERT OR IGNORE INTO division_sources (division_id, source_id) VALUES (?, ?)",
                        (division_id, source_id)
                    )
                    inserted_associations += 1
                    print(f"  Associated with source {source_id}")
        
        # Commit changes
        conn.commit()
        
        print(f"\n=== SUMMARY ===")
        print(f"Total divisions processed: {len(divisions_data)}")
        print(f"New divisions inserted: {inserted_divisions}")
        print(f"Source associations created: {inserted_associations}")
        print(f"Skipped: {skipped_count}")
        
        # Show final count
        final_count = c.execute("SELECT COUNT(*) FROM divisions").fetchone()[0]
        assoc_count = c.execute("SELECT COUNT(*) FROM division_sources").fetchone()[0]
        print(f"Total divisions in database: {final_count}")
        print(f"Total source associations: {assoc_count}")
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    insert_divisions_data()
