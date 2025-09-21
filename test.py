import trafilatura
import pprint
from deep_translator import GoogleTranslator
from bs4 import BeautifulSoup
import requests

# url = "https://careers.motherson.com/en/job/lkw-fahrer-m-w-d-661947"

# response = requests.get(url)
# soup = BeautifulSoup(response.text, 'html.parser')
# links = soup.find_all('a')
# for link in links:
#     print(link.get('href'))


downloaded = trafilatura.fetch_url("https://careers.motherson.com/en/job/associate-ma-m-f-d-ezegj8r93au717luphhc6fhuzz477ih")
result = trafilatura.extract(downloaded, include_tables=True)

if result:
    # Detect language and translate
    translator = GoogleTranslator(source='auto', target='en')
    
    # Split into chunks if text is too long (Google has limits)
    def translate_long_text(text, chunk_size=4500):
        if len(text) <= chunk_size:
            return translator.translate(text)
        
        # Split into chunks
        chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
        translated_chunks = []
        
        for chunk in chunks:
            try:
                translated = translator.translate(chunk)
                translated_chunks.append(translated)
            except Exception as e:
                print(f"Error translating chunk: {e}")
                translated_chunks.append(chunk)  # Keep original if translation fails
                
        return ' '.join(translated_chunks)
    
    translated_text = translate_long_text(result)
    
    print("=== ORIGINAL ===")
    pprint.pprint(result)
    print("\n=== TRANSLATED ===")
    pprint.pprint(translated_text)

