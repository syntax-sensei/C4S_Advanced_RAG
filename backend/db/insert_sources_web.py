import sqlite3
import json
import os

# Use absolute path instead of relative import
current_dir = os.path.dirname(os.path.abspath(__file__))
json_file = os.path.join(os.path.dirname(current_dir), "data", "cache", "webpage", "motherson_site.json")

# Connect to the database with absolute path
conn = sqlite3.connect(os.path.join(current_dir, "entities.db"))

def insert_source_from_json(conn, json_file):
    print(f"Opening JSON file: {json_file}")
    with open(json_file, "r", encoding="utf-8") as f:
        data_list = json.load(f)

    # Check if the sources table exists, if not create it
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS sources (
            id TEXT PRIMARY KEY,
            type TEXT,
            url TEXT,
            file_path TEXT,
            title TEXT,
            page_number INTEGER,
            publish_date TEXT,
            fetched_at TEXT,
            location TEXT,
            language TEXT
        )
    ''')
    
    # Handle the case where data is a list of items
    count = 0
    for item in data_list:
        cur.execute("""
            INSERT INTO sources
            (id, type, url, file_path, title, page_number, publish_date, fetched_at, location, language)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item.get("id"),
            item.get("type"),
            item.get("url"),
            item.get("file_path"),
            item.get("title"),
            item.get("page_number"),
            item.get("publish_date"),
            item.get("fetched_at"),
            item.get("location"),
            item.get("language_original", item.get("language"))
        ))
        count += 1
    
    conn.commit()
    print(f"Inserted {count} items from {json_file}")

# Run the function to insert the data
insert_source_from_json(conn, json_file)

# Verify
print("\nVerifying inserted data:")
for row in conn.execute("SELECT * FROM sources where id like 'src_web_%' LIMIT 10"):
    print(row)
