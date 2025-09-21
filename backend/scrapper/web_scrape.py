from bs4 import BeautifulSoup
from dotenv import load_dotenv
import trafilatura
import requests
import pprint

load_dotenv()

url = 'https://www.motherson.com/'
reqs = requests.get(url)
soup = BeautifulSoup(reqs.text, 'html.parser')

urls = []
for link in soup.find_all('a'):
    urls.append(link.get('href'))
pprint.pprint(urls)

# for links in urls:
#     downloaded = trafilatura.fetch_url(links)
#     result = trafilatura.extract(downloaded, include_tables=True, include_formatting=True)
#     pprint.pprint(result)
