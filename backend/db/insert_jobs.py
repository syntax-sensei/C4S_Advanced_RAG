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

def insert_jobs_data():
    """Insert jobs data from JSON into database"""
    
    # Load the JSON data
    print("Loading normalized entities JSON...")
    data = load_normalized_entities()
    jobs_data = data.get('jobs', [])
    
    print(f"Found {len(jobs_data)} jobs in JSON")
    
    # Connect to database
    conn = sqlite3.connect('backend/db/entities.db')
    c = conn.cursor()
    
    try:
        # Create junction table if it doesn't exist
        c.execute("""
            CREATE TABLE IF NOT EXISTS job_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                source_id INTEGER NOT NULL,
                FOREIGN KEY (job_id) REFERENCES jobs (id),
                FOREIGN KEY (source_id) REFERENCES sources (id),
                UNIQUE(job_id, source_id)
            )
        """)
        
        inserted_jobs = 0
        inserted_associations = 0
        skipped_count = 0
        
        for job_data in jobs_data:
            job_title = job_data.get('text', '').strip()
            source_ids = job_data.get('source_ids', [])
            
            if not job_title:
                print(f"Skipping job with empty title: {job_data}")
                skipped_count += 1
                continue
            
            # Validate source IDs
            valid_source_ids = validate_source_ids(c, source_ids)
            
            if not valid_source_ids:
                print(f"Skipping job '{job_title}' - no valid source IDs")
                skipped_count += 1
                continue
            
            # Check if job already exists (one record per job title)
            existing_job = c.execute(
                "SELECT id FROM jobs WHERE title = ?",
                (job_title,)
            ).fetchone()
            
            if existing_job:
                job_id = existing_job[0]
                print(f"Job '{job_title}' already exists (ID: {job_id})")
            else:
                # Insert new job (use the first source_id for the main table)
                primary_source_id = valid_source_ids[0]
                c.execute(
                    "INSERT INTO jobs (title, source_id) VALUES (?, ?)",
                    (job_title, primary_source_id)
                )
                job_id = c.lastrowid
                inserted_jobs += 1
                print(f"Inserted new job: '{job_title}' (ID: {job_id})")
            
            # Now handle source associations
            for source_id in valid_source_ids:
                # Check if this association already exists
                existing_assoc = c.execute(
                    "SELECT 1 FROM job_sources WHERE job_id = ? AND source_id = ?",
                    (job_id, source_id)
                ).fetchone()
                
                if not existing_assoc:
                    c.execute(
                        "INSERT OR IGNORE INTO job_sources (job_id, source_id) VALUES (?, ?)",
                        (job_id, source_id)
                    )
                    inserted_associations += 1
                    print(f"  Associated with source {source_id}")
        
        # Commit changes
        conn.commit()
        
        print(f"\n=== SUMMARY ===")
        print(f"Total jobs processed: {len(jobs_data)}")
        print(f"New jobs inserted: {inserted_jobs}")
        print(f"Source associations created: {inserted_associations}")
        print(f"Skipped: {skipped_count}")
        
        # Show final count
        final_count = c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        assoc_count = c.execute("SELECT COUNT(*) FROM job_sources").fetchone()[0]
        print(f"Total jobs in database: {final_count}")
        print(f"Total source associations: {assoc_count}")
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    insert_jobs_data()
