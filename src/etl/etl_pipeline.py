"""
ETL Pipeline
Cleans text, splits into chunks, prepares for embeddings
"""

import os
import re
import csv
import sqlite3
from datetime import datetime


class ETLPipeline:
    """Simple ETL pipeline for processing scraped data"""
    
    def __init__(self, input_dir="data/raw", output_dir="data/processed"):
        self.input_dir = input_dir
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
    def clean_text(self, text):
        """Clean text: remove extra spaces, normalize"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove leading/trailing spaces
        text = text.strip()
        return text
    
    def clean_date(self, date_str):
        """Clean and normalize date format"""
        if not date_str or date_str == "Not found":
            return ""
        
        # Try to parse common date formats
        date_patterns = [
            r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})',  # DD/MM/YYYY or DD-MM-YYYY
            r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})',  # YYYY/MM/DD
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, date_str)
            if match:
                try:
                    if len(match.group(3)) == 4:  # DD/MM/YYYY format
                        day, month, year = match.groups()
                        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    else:  # YYYY/MM/DD format
                        year, month, day = match.groups()
                        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                except:
                    pass
        
        return date_str
    
    def estimate_tokens(self, text):
        """Simple token estimation (rough: 1 token ≈ 4 characters)"""
        return len(text) // 4
    
    def split_into_chunks(self, text, min_tokens=800, max_tokens=1000):
        """Split text into chunks of 800-1000 tokens"""
        if not text:
            return []
        
        chunks = []
        # Simple splitting by sentences first
        sentences = re.split(r'[.!?]\s+', text)
        
        current_chunk = ""
        current_tokens = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            sentence_tokens = self.estimate_tokens(sentence)
            
            # If adding this sentence would exceed max, save current chunk
            if current_tokens + sentence_tokens > max_tokens and current_tokens >= min_tokens:
                chunks.append(current_chunk.strip())
                current_chunk = sentence
                current_tokens = sentence_tokens
            else:
                current_chunk += " " + sentence if current_chunk else sentence
                current_tokens += sentence_tokens
        
        # Add remaining chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def load_from_csv(self, filename="mospi_data.csv"):
        """Load data from CSV"""
        csv_path = os.path.join(self.input_dir, filename)
        if not os.path.exists(csv_path):
            print(f"CSV file not found: {csv_path}")
            return []
        
        data = []
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        
        return data
    
    def load_from_sqlite(self, db_path="data/raw/mospi_data.db"):
        """Load data from SQLite"""
        if not os.path.exists(db_path):
            print(f"Database file not found: {db_path}")
            return []
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM mospi_data')
        
        columns = [description[0] for description in cursor.description]
        data = []
        for row in cursor.fetchall():
            data.append(dict(zip(columns, row)))
        
        conn.close()
        return data
    
    def process(self, use_sqlite=True):
        """Run ETL pipeline"""
        # Load data
        if use_sqlite:
            data = self.load_from_sqlite()
        else:
            data = self.load_from_csv()
        
        if not data:
            print("No data to process")
            return
        
        processed_chunks = []
        
        for item in data:
            # Clean fields
            title = self.clean_text(item.get('title', ''))
            summary = self.clean_text(item.get('summary', ''))
            pdf_text = self.clean_text(item.get('pdf_text', ''))
            date = self.clean_date(item.get('date', ''))
            
            # Combine text for chunking
            full_text = f"{title}. {summary}. {pdf_text}"
            full_text = self.clean_text(full_text)
            
            # Split into chunks
            chunks = self.split_into_chunks(full_text)
            
            # Create processed chunks with metadata
            for idx, chunk in enumerate(chunks):
                chunk_data = {
                    'chunk_id': f"{item.get('url_hash', 'unknown')}_{idx}",
                    'url_hash': item.get('url_hash', ''),
                    'title': title,
                    'date': date,
                    'category': item.get('category', ''),
                    'url': item.get('url', ''),
                    'chunk_text': chunk,
                    'chunk_index': idx,
                    'total_chunks': len(chunks)
                }
                processed_chunks.append(chunk_data)
        
        # Save processed chunks
        self.save_processed_chunks(processed_chunks)
        print(f"Processed {len(processed_chunks)} chunks from {len(data)} documents")
        
        return processed_chunks
    
    def save_processed_chunks(self, chunks):
        """Save processed chunks to CSV"""
        csv_path = os.path.join(self.output_dir, "processed_chunks.csv")
        
        if not chunks:
            return
        
        fieldnames = ['chunk_id', 'url_hash', 'title', 'date', 'category', 'url', 
                     'chunk_text', 'chunk_index', 'total_chunks']
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(chunks)
        
        print(f"Saved {len(chunks)} processed chunks to {csv_path}")


if __name__ == "__main__":
    etl = ETLPipeline()
    etl.process()
