import trafilatura
import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
from googletrans import Translator
import re
from bs4 import BeautifulSoup

# Initialize translator
translator = Translator()

# File paths
search_links_path = os.path.join(os.path.dirname(__file__), "links", "search_links.txt")
motherson_site_json = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cache", "webpage", "motherson_site.json")

# Ensure directories exist
os.makedirs(os.path.dirname(motherson_site_json), exist_ok=True)

def extract_clean_text(url):
    """Extract clean text from URL using trafilatura"""
    try:
        downloaded = trafilatura.fetch_url(url)
        result = trafilatura.extract(downloaded, include_tables=True)
        # Try to extract title from downloaded HTML
        title = ""
        location = ""
        
        if downloaded:
            import re
            title_match = re.search(r'<title>(.*?)</title>', downloaded, re.IGNORECASE)
            if title_match:
                title = title_match.group(1).strip()
            
            # Extract location for job postings
            if "/job/" in url or "career" in url:
                soup = BeautifulSoup(downloaded, 'html.parser')
                
                # Look for the specific location anchor tag
                location_anchor = soup.select_one('a.css-1o8xcwm.e1atz3qw0[href*="/country/"]')
                if location_anchor:
                    location = location_anchor.text.strip()
        
        # Check language and translate if not English
        if result:
            try:
                # Detect language
                detected = translator.detect(result[:500])  # Use first 500 chars for detection
                
                # If not English, translate both text and title
                if detected.lang != 'en':
                    print(f"  Detected language: {detected.lang}. Translating to English...")
                    result = translator.translate(result, dest='en').text
                    
                    if title:
                        title = translator.translate(title, dest='en').text
            except Exception as e:
                print(f"  Translation error: {e}. Using original text.")
        
        return result, title, location
    except Exception as e:
        print(f"Error extracting from {url}: {e}")
        return "", "", ""


async def fetch_with_delay(url, idx):
    """Fetch URL with trafilatura and add 2-second delay"""
    print(f"Fetching {idx}: {url}")
    
    text, title, location = extract_clean_text(url)
    
    # Create JSON entry
    entry = {
        "id": f"src_web_{idx:03d}",
        "type": "webpage",
        "url": url,
        "title": title,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "text": text,
        "language_original": "en"  # Default to English
    }
    
    # Add location for job pages
    if location:
        entry["location"] = location
    
    # Wait 2 seconds to respect the site
    await asyncio.sleep(2)
    
    return entry


async def build_cache():
    """Main function to build the cache"""
    # Read URLs from search_links.txt
    with open(search_links_path, 'r') as f:
        urls = [line.strip() for line in f if line.strip()]
    
    # Initialize the JSON file with an empty array
    with open(motherson_site_json, 'w', encoding='utf-8') as f:
        f.write("[\n")
    
    # Process URLs sequentially with delay
    for i, url in enumerate(urls, 1):
        entry = await fetch_with_delay(url, i)
        
        with open(motherson_site_json, 'a', encoding='utf-8') as f:
            json_str = json.dumps(entry, indent=2, ensure_ascii=False)
            if i < len(urls):
                f.write(json_str + ",\n")
            else:
                f.write(json_str + "\n")
        
        print(f"Saved entry {i}/{len(urls)}: {url}")
    
    # Close the JSON array
    with open(motherson_site_json, 'a', encoding='utf-8') as f:
        f.write("]\n")
    
    print(f"Cache built successfully with {len(urls)} entries in {motherson_site_json}")


if __name__ == "__main__":

    asyncio.run(build_cache())



