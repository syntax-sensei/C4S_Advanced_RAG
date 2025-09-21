from bs4 import BeautifulSoup
import trafilatura
import requests
import pprint
import os
import pathlib

base_url = "https://www.motherson.com"
carrer_url="https://careers.motherson.com"
all_links = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\scrapper\links\all_links.txt"
search_links = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\scrapper\links\search_links.txt"
deep_search_links = r"C:\Users\Aditya Sebastian\Desktop\C4S\backend\scrapper\links\deep_links.txt"

reqs = requests.get(base_url)
soup = BeautifulSoup(reqs.text, 'html.parser')

def get_all_links():

    # This will get all the links on the page and store them in all_links.txt and then filter them and store it into search_links.txt.
    # Post this some manual cleaning of the search_links.txt file was required to remove unwanted links.

    for link in soup.find_all('a'):
        with open(all_links, 'a') as all_file:
            all_file.write(link.get('href') + '\n')

    try:
        with open(all_links, 'r') as all_file:

            for url in all_file:

                url = url.strip()

                if url.startswith('http') and not url.endswith(".pdf"):
                    with open(search_links, 'a') as search_file:
                        search_file.write(url + '\n')
                elif url.startswith('/') and not url.endswith(".pdf"):
                    full_url = base_url + url
                    with open(search_links, 'a') as search_file:
                        search_file.write(full_url + '\n')
                
        
    except FileNotFoundError:
        print("Error: 'links.txt' not found.")

    except Exception as e:
        print(f"An error occurred: {e}")

def deep_search():
    

    with open(deep_search_links, 'r') as deep_file:

        for url in deep_file:
            url = url.strip()

            try:
                reqs = requests.get(url)
                soup = BeautifulSoup(reqs.text, 'html.parser')

                with open(all_links, 'a') as out:
                    for a in soup.find_all('a', href=True):
                        if a['href'] not in all_links:
                            out.write(a['href'] + '\n')

            except Exception as e:
                print(f"Error fetching {url}: {e}")


def filter_links():
    
    processed_urls = set()
    
    with open(all_links, 'r') as all_urls:

        for url in all_urls:

            url = url.strip()

            forbidden_endings = (".pdf", ".html", "cookies-policy", "privacy-policy", "search", 
            "video-gallery", "policies")

            try:
                if url.startswith('http') and not url.endswith(forbidden_endings):
                    if url not in processed_urls:
                        processed_urls.add(url)
                        with open(search_links, 'a') as search_file:
                            search_file.write(url + '\n')
                elif url.startswith('/') and not url.endswith(forbidden_endings) and not url.startswith('/en/job'):
                    full_url = base_url + url
                    if full_url not in processed_urls:
                        processed_urls.add(full_url)
                        with open(search_links, 'a') as search_file:
                            search_file.write(full_url + '\n')
                elif url.startswith('/en/job') and not url.endswith(forbidden_endings):
                    full_url = carrer_url + url
                    if full_url not in processed_urls:
                        processed_urls.add(full_url)
                        with open(search_links, 'a') as search_file:
                            search_file.write(full_url + '\n')

            except Exception as e:
                print(f"Error: {e}")

if __name__ == "__main__":
    filter_links()


