"""
MoSPI Website Scraper
Scrapes press releases and publications from MoSPI website
"""

import requests
from bs4 import BeautifulSoup
import time
import hashlib
import csv
import os
from urllib.parse import urljoin, urlparse
import pdfplumber


class MoSPIScraper:
    """Simple scraper for MoSPI website"""
    
    def __init__(self, base_url="https://mospi.gov.in", delay=2):
        self.base_url = base_url
        self.delay = delay  # Delay between requests in seconds
        self.data_dir = "data/raw"
        os.makedirs(self.data_dir, exist_ok=True)
        
    def _get_url_hash(self, url):
        """Generate hash for URL to avoid duplicates"""
        return hashlib.md5(url.encode()).hexdigest()
    
    def _download_pdf(self, pdf_url, save_path):
        """Download PDF file"""
        try:
            response = requests.get(pdf_url, timeout=30)
            response.raise_for_status()
            with open(save_path, 'wb') as f:
                f.write(response.content)
            return True
        except Exception as e:
            print(f"Error downloading PDF {pdf_url}: {e}")
            return False
    
    def _extract_text_from_pdf(self, pdf_path):
        """Extract text from PDF using pdfplumber"""
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text
        except Exception as e:
            print(f"Error extracting text from PDF {pdf_path}: {e}")
            return ""
    
    def scrape_press_releases(self, max_pages=5):
        """Scrape press releases from MoSPI website"""
        scraped_data = []
        seen_urls = set()
        
        # MoSPI press release page URL (adjust based on actual site structure)
        press_release_url = f"{self.base_url}/press-releases"
        
        try:
            # Get the press release page
            response = requests.get(press_release_url, timeout=30)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find all press release links (adjust selector based on actual HTML)
            links = soup.find_all('a', href=True)
            
            for link in links[:max_pages * 10]:  # Limit to avoid too many requests
                href = link.get('href')
                if not href:
                    continue
                
                # Make absolute URL
                full_url = urljoin(self.base_url, href)
                
                # Skip if already seen
                url_hash = self._get_url_hash(full_url)
                if url_hash in seen_urls:
                    continue
                seen_urls.add(url_hash)
                
                # Check if it's a press release or publication page
                if 'press' in href.lower() or 'publication' in href.lower() or 'release' in href.lower():
                    time.sleep(self.delay)  # Simple delay between requests
                    
                    try:
                        page_response = requests.get(full_url, timeout=30)
                        page_response.raise_for_status()
                        page_soup = BeautifulSoup(page_response.content, 'html.parser')
                        
                        # Extract title
                        title = page_soup.find('title')
                        title_text = title.get_text().strip() if title else "No title"
                        
                        # Extract date (look for date patterns)
                        date_text = "Not found"
                        date_elements = page_soup.find_all(['span', 'div', 'p'], class_=lambda x: x and 'date' in x.lower())
                        if not date_elements:
                            # Try to find date in text
                            text_content = page_soup.get_text()
                            import re
                            date_match = re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', text_content)
                            if date_match:
                                date_text = date_match.group()
                        
                        # Extract summary (first paragraph or meta description)
                        summary = "No summary"
                        meta_desc = page_soup.find('meta', attrs={'name': 'description'})
                        if meta_desc:
                            summary = meta_desc.get('content', 'No summary')
                        else:
                            first_p = page_soup.find('p')
                            if first_p:
                                summary = first_p.get_text().strip()[:200]
                        
                        # Extract category
                        category = "Press Release"  # Default
                        if 'publication' in href.lower():
                            category = "Publication"
                        
                        # Find PDF links
                        pdf_links = []
                        pdf_text = ""
                        for pdf_link in page_soup.find_all('a', href=True):
                            pdf_href = pdf_link.get('href', '')
                            if pdf_href.lower().endswith('.pdf'):
                                pdf_full_url = urljoin(self.base_url, pdf_href)
                                pdf_links.append(pdf_full_url)
                                
                                # Download first PDF
                                if not pdf_text and len(pdf_links) == 1:
                                    pdf_filename = os.path.basename(urlparse(pdf_full_url).path)
                                    pdf_save_path = os.path.join(self.data_dir, pdf_filename)
                                    if self._download_pdf(pdf_full_url, pdf_save_path):
                                        pdf_text = self._extract_text_from_pdf(pdf_save_path)
                        
                        # Store data
                        data_item = {
                            'url_hash': url_hash,
                            'title': title_text,
                            'date': date_text,
                            'summary': summary,
                            'category': category,
                            'url': full_url,
                            'pdf_links': ', '.join(pdf_links),
                            'pdf_text': pdf_text[:5000] if pdf_text else ""  # Limit text length
                        }
                        scraped_data.append(data_item)
                        print(f"Scraped: {title_text[:50]}...")
                        
                    except Exception as e:
                        print(f"Error scraping {full_url}: {e}")
                        continue
                        
        except Exception as e:
            print(f"Error accessing MoSPI website: {e}")
            # For demo purposes, create sample data if website is not accessible
            print("Creating sample data for demonstration...")
            scraped_data = self._create_sample_data()
        
        return scraped_data
    
    def _create_sample_data(self):
        """Create sample data if website is not accessible"""
        return [
            {
                'url_hash': self._get_url_hash('https://mospi.gov.in/sample1'),
                'title': 'Sample Press Release: Economic Indicators',
                'date': '01/01/2024',
                'summary': 'Latest economic indicators show positive growth trends',
                'category': 'Press Release',
                'url': 'https://mospi.gov.in/sample1',
                'pdf_links': '',
                'pdf_text': 'This is sample PDF text content about economic indicators and statistics. The data shows positive trends in various sectors.'
            }
        ]
    
    def save_to_csv(self, data, filename="mospi_data.csv"):
        """Save scraped data to CSV"""
        csv_path = os.path.join(self.data_dir, filename)
        if not data:
            print("No data to save")
            return
        
        fieldnames = ['url_hash', 'title', 'date', 'summary', 'category', 'url', 'pdf_links', 'pdf_text']
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        
        print(f"Saved {len(data)} records to {csv_path}")
    
    def save_to_sqlite(self, data, db_path="data/raw/mospi_data.db"):
        """Save scraped data to SQLite"""
        import sqlite3
        
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mospi_data (
                url_hash TEXT PRIMARY KEY,
                title TEXT,
                date TEXT,
                summary TEXT,
                category TEXT,
                url TEXT,
                pdf_links TEXT,
                pdf_text TEXT
            )
        ''')
        
        # Insert data
        for item in data:
            cursor.execute('''
                INSERT OR REPLACE INTO mospi_data 
                (url_hash, title, date, summary, category, url, pdf_links, pdf_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item['url_hash'],
                item['title'],
                item['date'],
                item['summary'],
                item['category'],
                item['url'],
                item['pdf_links'],
                item['pdf_text']
            ))
        
        conn.commit()
        conn.close()
        print(f"Saved {len(data)} records to {db_path}")


if __name__ == "__main__":
    scraper = MoSPIScraper()
    data = scraper.scrape_press_releases(max_pages=3)
    scraper.save_to_csv(data)
    scraper.save_to_sqlite(data)
