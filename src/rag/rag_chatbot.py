"""
RAG Chatbot
Uses SentenceTransformers for embeddings, FAISS for vector search, LLaMA via Ollama
"""

import os
import csv
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
import requests
import json


class RAGChatbot:
    """Simple RAG chatbot using LLaMA and vector search"""
    
    def __init__(self, ollama_url="http://localhost:11434", model_name="llama3"):
        self.ollama_url = ollama_url
        self.model_name = model_name
        
        # Load embedding model
        print("Loading embedding model...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize vector store
        self.vector_store = None
        self.chunks = []
        self.metadata = []
        
    def load_processed_chunks(self, csv_path="data/processed/processed_chunks.csv"):
        """Load processed chunks from CSV"""
        if not os.path.exists(csv_path):
            print(f"Processed chunks file not found: {csv_path}")
            return False
        
        chunks = []
        metadata = []
        
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                chunks.append(row['chunk_text'])
                metadata.append({
                    'chunk_id': row['chunk_id'],
                    'title': row['title'],
                    'url': row['url'],
                    'date': row['date'],
                    'category': row['category']
                })
        
        self.chunks = chunks
        self.metadata = metadata
        print(f"Loaded {len(chunks)} chunks")
        return True
    
    def build_vector_store(self):
        """Build FAISS vector store from chunks"""
        if not self.chunks:
            print("No chunks to index")
            return False
        
        print("Creating embeddings...")
        # Generate embeddings for all chunks
        embeddings = self.embedding_model.encode(self.chunks, show_progress_bar=True)
        embeddings = np.array(embeddings).astype('float32')
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.vector_store = faiss.IndexFlatL2(dimension)
        self.vector_store.add(embeddings)
        
        print(f"Built vector store with {self.vector_store.ntotal} vectors")
        return True
    
    def search(self, query, top_k=3):
        """Search for relevant chunks"""
        if self.vector_store is None or len(self.chunks) == 0:
            return []
        
        # Encode query
        query_embedding = self.embedding_model.encode([query])
        query_embedding = np.array(query_embedding).astype('float32')
        
        # Search
        distances, indices = self.vector_store.search(query_embedding, top_k)
        
        # Get results with metadata
        results = []
        for idx, dist in zip(indices[0], distances[0]):
            if idx < len(self.chunks):
                results.append({
                    'chunk': self.chunks[idx],
                    'metadata': self.metadata[idx],
                    'distance': float(dist)
                })
        
        return results
    
    def call_llama(self, prompt):
        """Call LLaMA via Ollama API"""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=75  # Increased timeout for slower responses
            )
            response.raise_for_status()
            result = response.json()
            return result.get('response', '')
        except requests.exceptions.Timeout:
            print("Error: Ollama request timed out")
            return None
        except requests.exceptions.ConnectionError:
            print("Error: Cannot connect to Ollama. Make sure Ollama is running.")
            return None
        except Exception as e:
            print(f"Error calling Ollama: {e}")
            return None
    
    def answer(self, question):
        """Answer question using RAG"""
        # Search for relevant chunks
        search_results = self.search(question, top_k=3)
        
        if not search_results:
            return {
                'answer': "I don't have that in my data",
                'sources': []
            }
        
        # Build context from retrieved chunks
        context = "\n\n".join([result['chunk'] for result in search_results])
        
        # Create prompt for LLaMA
        prompt = f"""Based on the following context, answer the question. 
If the answer is not in the context, say "I don't have that in my data".

Context:
{context}

Question: {question}

Answer:"""
        
        # Get answer from LLaMA
        answer = self.call_llama(prompt)
        
        if answer is None:
            return {
                'answer': "I don't have that in my data",
                'sources': []
            }
        
        # Check if answer indicates no data found
        if "don't have" in answer.lower() or "not in" in answer.lower():
            answer = "I don't have that in my data"
        
        # Extract sources
        sources = []
        seen_titles = set()
        for result in search_results:
            title = result['metadata']['title']
            url = result['metadata']['url']
            if title not in seen_titles:
                sources.append({
                    'title': title,
                    'url': url
                })
                seen_titles.add(title)
        
        return {
            'answer': answer,
            'sources': sources
        }
    
    def initialize(self):
        """Initialize RAG system: load chunks and build vector store"""
        if self.load_processed_chunks():
            return self.build_vector_store()
        return False


if __name__ == "__main__":
    chatbot = RAGChatbot()
    if chatbot.initialize():
        # Test query
        result = chatbot.answer("What are the latest economic indicators?")
        print(f"Answer: {result['answer']}")
        print(f"Sources: {result['sources']}")
