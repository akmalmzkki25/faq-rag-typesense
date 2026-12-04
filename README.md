# faq-rag-typesense

A retrieval-augmented chatbot for the public Siloam Hospitals FAQ (Indonesian). A FastAPI service looks up matching FAQ entries in Typesense and asks Google Gemini to answer from them, so answers stay grounded in the hospital's own published content instead of the model's general knowledge.

## How it works

```mermaid
flowchart LR
    A[data/faq_dataset.json<br/>301 FAQ entries] -->|POST /setup/load-from-file| B[jina-embeddings-v4<br/>question embedding, 512 dims]
    B --> C[(Typesense collection)]
    Q[User question] --> R{SEARCH_STRATEGY}
    R -->|keyword| C
    R -->|vector / hybrid| K[Stopword removal + KeyBERT keywords<br/>+ query embedding] --> C
    C -->|top-k FAQ entries| G[Gemini prompt with context]
    G --> AN[Answer + sources]
```

1. **Ingest.** `notebook/preprocessing.ipynb` merged the scraped general FAQ, per-hospital FAQ and hospital directory into `data/faq_dataset.json`, tagging hospital-specific entries with name, city, province and address.
2. **Embed and index.** `POST /setup/load-from-file` recreates the Typesense collection, embeds every question with `jinaai/jina-embeddings-v4` (truncated to `EMBEDDING_DIM`, 512 by default) and upserts the documents.
3. **Retrieve.** `/search` and `/chat` query Typesense with one of three strategies:
   - `keyword` (default): weighted full-text search over question, answer, hospital, city and province, with typo tolerance and prefix matching.
   - `vector`: the query is lowercased, Indonesian stopwords (Sastrawi) are removed, KeyBERT extracts up to five keywords, and those are embedded for a nearest-neighbour search.
   - `hybrid`: the same keyword string drives both the text query and the vector query in one Typesense request.
4. **Generate.** The retrieved entries are formatted into an Indonesian prompt and sent to Gemini. If nothing was retrieved, Gemini gets a fallback prompt that tells it to suggest contacting the hospital. The response includes the answer, the entries used and a `context_used` flag.

## Features

- REST API for chat, raw FAQ search, health and collection setup, with OpenAPI docs at `/docs`
- Three retrieval modes selected by one environment variable
- Hospital metadata (name, city, province, address) on every result
- Embedding and keyword models load on first use, so keyword-only deployments never load them
- Browser UI with a chat panel and a search panel, markdown rendering sanitized with DOMPurify, and a server status indicator

## Tech stack

| Layer | Technology |
|-------|------------|
| API | FastAPI, Pydantic v2, pydantic-settings, Uvicorn |
| Search | Typesense 0.25 (full-text and vector search) |
| Embeddings | sentence-transformers with `jinaai/jina-embeddings-v4` |
| Query preprocessing | Sastrawi (Indonesian stopwords), KeyBERT (`all-MiniLM-L6-v2`) |
| Generation | Google Gemini (`gemini-2.0-flash`) via `google-generativeai` |
| UI | Vanilla JavaScript, marked, DOMPurify |
| Infra | Docker Compose (Typesense) |

## Project structure

```text
main.py                  FastAPI app, CORS, lifespan that builds the RAG engine
api/routes/              chat.py (/chat, /search), setup.py (/setup/*), health.py
core/rag_engine.py       Orchestrates retrieval and generation
services/                Typesense client and indexing; Gemini prompts and calls
utils/                   Query preprocessing and embedding/search strategies
models/schemas.py        Request and response models
config/settings.py       Environment-based settings with validation
app/                     Static chat UI (index.html, js/, css/)
data/                    FAQ dataset (JSON) and sample evaluation questions (CSV)
notebook/                Data preparation and manual API/search experiments
```

## Quickstart

### Prerequisites

- Python 3.12
- Docker with Docker Compose
- A Google Gemini API key
- For indexing: enough disk and memory for `jina-embeddings-v4` (a multi-GB download from Hugging Face; a GPU makes embedding the 301 questions much faster)

### 1. Configure

```bash
cp .env.example .env
# Set TYPESENSE_API_KEY to any random string and GOOGLE_API_KEY to your Gemini key
```

### 2. Start Typesense

```bash
docker compose up -d
```

Compose reads `TYPESENSE_API_KEY` and `TYPESENSE_PORT` from `.env`.

### 3. Install and run the API

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### 4. Build the collection

```bash
curl -X POST "http://localhost:8000/setup/load-from-file?file_path=data/faq_dataset.json"
```

This drops and recreates the collection, downloads the embedding model on first run, embeds every question and indexes the dataset. Expect a response like:

```json
{
  "message": "Successfully loaded and indexed FAQ data from data/faq_dataset.json",
  "collection_name": null,
  "indexed_count": 301
}
```

### 5. Open the UI

```bash
python -m http.server 5500 --directory app
```

Then open http://localhost:5500. The UI calls `http://localhost:8000` by default; to use another backend, define `window.FAQ_API_BASE_URL` before `js/config.js` loads in `app/index.html`.

### 6. Ask a question from the command line

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Di mana ada lokasi Rumah Sakit Siloam?", "max_results": 3}'
```

The response has this shape (the answer text is generated, so it will vary):

```json
{
  "answer": "Siloam Hospitals memiliki 41 rumah sakit: 14 di Jabodetabek dan 27 lainnya di Jawa, Sumatera, Kalimantan, Sulawesi, serta Bali dan Nusa Tenggara.",
  "search_results": [
    {
      "question": "Di mana ada lokasi Rumah Sakit Siloam?",
      "answer": "Ada 41 Rumah Sakit modern yang terdiri dari 14 Rumah Sakit di Jabodetabek dan 27 rumah sakit yang tersebar di Jawa, Sumatera, Kalimantan, Sulawesi, serta Bali dan Nusa Tenggara.",
      "source": "faq_general",
      "hospital_name": null,
      "city": null,
      "province": null,
      "address": null,
      "score": 578730123365187705
    }
  ],
  "context_used": true,
  "query_processed": "Di mana ada lokasi Rumah Sakit Siloam?"
}
```

## API endpoints

| Method | Path | Input | Description |
|--------|------|-------|-------------|
| GET | `/` | - | Service name, version and status |
| GET | `/health` | - | Typesense connectivity and whether a Gemini key is set |
| POST | `/chat` | JSON `{question, max_results}` (1-500 chars, 1-20 results) | Retrieve FAQ entries and generate an answer |
| POST | `/search` | Query `query` (1-200 chars), `max_results` (1-20) | Return matching FAQ entries without generation |
| POST | `/setup/create-collection` | - | Drop and recreate the Typesense collection |
| POST | `/setup/index-data` | JSON array of FAQ items | Embed and upsert items into the existing collection |
| POST | `/setup/load-from-file` | Query `file_path` (a `.json` file under `data/`) | Recreate the collection and index the file |

Upstream failures (Typesense or Gemini) return `502`; invalid input returns `400` or `422`.

## Configuration

All settings are read from environment variables or `.env`.

| Variable | Default | Description |
|----------|---------|-------------|
| `TYPESENSE_API_KEY` | required | Typesense admin key; also used by Docker Compose |
| `TYPESENSE_HOST` | `localhost` | Typesense host |
| `TYPESENSE_PORT` | `8108` | Typesense port; also the host port in Docker Compose |
| `TYPESENSE_PROTOCOL` | `http` | `http` or `https` |
| `COLLECTION_NAME` | `faq_collection_embeddings` | Typesense collection name |
| `SEARCH_STRATEGY` | `keyword` | `keyword`, `vector` or `hybrid` |
| `EMBEDDING_MODEL` | `jinaai/jina-embeddings-v4` | sentence-transformers model used for indexing and vector queries |
| `EMBEDDING_DIM` | `512` | Embedding length stored in Typesense (128-2048); changing it requires re-indexing |
| `GOOGLE_API_KEY` | required | Gemini API key |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model name |
| `CORS_ORIGINS` | `["*"]` | JSON list of allowed origins |
| `API_TITLE`, `API_DESCRIPTION`, `API_VERSION` | see `config/settings.py` | OpenAPI metadata |

## Data

- `data/faq_dataset.json`: 301 question/answer pairs from the public Siloam Hospitals FAQ pages, with `source` set to `faq_general` or `faq_hospital` and hospital metadata where it applies.
- `data/faq_dataset_preprocessed.json`: the same entries lowercased with stopwords removed, used in experiments.
- `data/siloam_questions.csv`: sample user questions labelled by difficulty, for manual evaluation.
- Precomputed embeddings (`data/faq_collection_embeddings_*.json`) are not committed because the app never reads them. `POST /setup/load-from-file` regenerates embeddings while indexing, and `notebook/test.ipynb` shows how to dump them to JSON and import them into Typesense directly.

## Notes and limitations

- The `/setup/*` endpoints have no authentication and `create-collection` and `load-from-file` delete the existing collection. Run them locally only.
- `/health` only checks that a Gemini key is configured; it does not call Gemini.
- `score` is Typesense's `text_match` value. Pure vector search results report `0`.
- Indexing embeds questions one at a time on the API process, which is slow on CPU.
- `google-generativeai` is Google's legacy Python SDK; moving to `google-genai` would be the next upgrade.
- `notebook/preprocessing.ipynb` expects the raw scraped JSON files in `notebook/dataset/`, which are not included. Its output, `data/faq_dataset.json`, is.
- There is no automated test suite yet.

## License

[MIT](LICENSE)
