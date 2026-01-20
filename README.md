# MoSPI RAG Chatbot

Simple RAG chatbot for querying MoSPI (Ministry of Statistics and Programme Implementation) press releases and publications.

## Setup

1. **Python Version Management (pyenv):**
```bash
# Install pyenv (if not already installed)
brew install pyenv

# Add pyenv to your shell (add to ~/.zshrc)
export PYENV_ROOT="$HOME/.pyenv"
[[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"

# Install Python 3.12.7
pyenv install 3.12.7

# Set local version for this project
pyenv local 3.12.7

# Create virtual environment
python -m venv venv
source venv/bin/activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Install and run Ollama with LLaMA 3:**
```bash
# Install Ollama from https://ollama.ai
ollama pull llama3
ollama serve
```

## Usage

### Step 1: Scrape Data

```bash
python -m src.scraper.mospi_scraper
```

This will:
- Scrape MoSPI press releases/publications
- Download at least one PDF
- Extract text from PDFs
- Save data to `data/raw/mospi_data.csv` and `data/raw/mospi_data.db`

### Step 2: Run ETL Pipeline

```bash
python -m src.etl.etl_pipeline
```

This will:
- Clean text and dates
- Split text into chunks (800-1000 tokens)
- Save processed chunks to `data/processed/processed_chunks.csv`

### Step 3: Start API Server

```bash
python -m src.api.api
```

API will run on `http://localhost:8000`

Endpoints:
- `GET /health` - Health check
- `POST /ask` - Ask a question (body: `{"question": "your question"}`)
- `POST /ingest` - Re-ingest data (optional)

### Step 4: Run UI

```bash
streamlit run src/ui/app.py
```

UI will open in your browser at `http://localhost:8501`

## Features

- **Scraper**: Scrapes MoSPI website, extracts metadata, downloads PDFs
- **ETL**: Cleans text, normalizes dates, splits into chunks
- **RAG**: Uses SentenceTransformers + FAISS for vector search, LLaMA 3 for generation
- **API**: FastAPI endpoints for chatbot interaction
- **UI**: Simple Streamlit interface

## Notes

- The scraper includes sample data generation if the MoSPI website is not accessible
- All code is synchronous (no async)
- Simple and minimal implementation
- Citations show title and URL for retrieved sources


## To run API

export PYENV_ROOT="$HOME/.pyenv" && export PATH="$PYENV_ROOT/bin:$PATH" && eval "$(pyenv init -)" && source venv/bin/activate && python --version && python -m src.api.api

## To run UI

streamlit run src/ui/app.py