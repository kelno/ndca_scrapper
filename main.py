import os
import logging
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("debug.log"),
        logging.StreamHandler()
    ]
)

def is_valid_url(url, base_domain):
    """Check if the URL is valid and belongs to the same domain."""
    parsed_url = urlparse(url)
    return parsed_url.netloc == base_domain and parsed_url.scheme in ["http", "https"]

def sanitize_filename(filename) -> str:
    return os.path.basename("".join(c if c.isalnum() else "_" for c in filename))

def generate_filename(title_elem, parsed_url):
    if title_elem:
        elem_text = title_elem.get_text()
        return f"{sanitize_filename(elem_text)}.txt"

    if not parsed_url or parsed_url == "/":
        parsed_url = "index"

    return f"{sanitize_filename(parsed_url)}.txt"

def extract_tbody_text(soup, page_url):
    """Extract text inside <tbody> tags and save to a file."""
    tbody_elements = soup.find(class_="cadre-centre")
    if not tbody_elements:
        return

    title = tbody_elements.find("span") # Use first span as title. Seems to work for all cases I've seen

    # Create a filename based on the page URL
    parsed_url = urlparse(page_url)
    filename = generate_filename(title, parsed_url) 

    output_dir = Path("output")
    if not output_dir.exists():
        output_dir.mkdir()

    # Extract and save text
    with open(output_dir / filename, "w", encoding="utf-8") as file:
        logging.debug(f"Writing file {filename}")
        file.write(page_url)
        file.write("\n\n")
        for tbody in tbody_elements:
            file.write(tbody.get_text(separator="\n", strip=True))
            file.write("\n\n")


def scrape_page(url, base_domain, visited_urls):
    """Scrape a single page and follow internal links."""
    if url in visited_urls:
        return

    logging.debug(f"Scrapping {url}")
    try:
        
        response = requests.get(url, timeout=60) # because website be slowww
        if response.status_code != 200:
            logging.error(f"Failed {url}:{response.status_code}")
            return

        soup = BeautifulSoup(response.text, "html.parser")
        visited_urls.add(url)

        # Extract and save <tbody> text
        extract_tbody_text(soup, url)

        # Follow internal links
        for link in soup.find_all("a", href=True):
            href = link["href"]
            full_url = urljoin(url, href)
            if is_valid_url(full_url, base_domain):
                scrape_page(full_url, base_domain, visited_urls)

    except Exception as e:
        logging.error(f"Error scraping {url}: {e}")


def main():
    start_url = "https://www.adc-ne.ch/adcn"  # Replace with the target website
    base_domain = urlparse(start_url).netloc
    visited_urls = set()

    logging.info(f"Starting to scrape: {start_url}")
    scrape_page(start_url, base_domain, visited_urls)
    logging.info("Scraping completed!")


if __name__ == "__main__":
    main()
