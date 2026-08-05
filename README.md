# HybridScribe

A hybrid (keyword + semantic) search engine over a self-built corpus of ~600
scraped news articles, with a hand-rolled BM25 implementation, a from-scratch
LMDB vector store, and a FastAPI + React search UI on top.

This is a solo pet project built to learn how search engines actually work
under the hood — not a wrapper around Elasticsearch or a vector DB SaaS. The
inverted index, BM25 scoring, chunking, and rank fusion are all hand-written.

> **Status:** the original AWS S3 bucket (article text) and the Postgres
> instance (metadata + inverted index) are not connected in this repo — see
> [Running it yourself](#running-it-yourself) below for how to stand up your
> own instance from the included dataset.

## What it does

1. Scrapes articles from a news site ([Haaretz](https://www.haaretz.co.il))
   with Playwright, using a saved login session for paywalled content.
2. Translates them to Russian with GPT-4o-mini.
3. Cleans and splits each article into overlapping chunks sized by an
   estimated token count (via `tiktoken`), not raw character count.
4. Lemmatizes each chunk with spaCy's Russian model and builds a classic
   **inverted index** (term → chunk → term frequency) directly in Postgres.
5. Embeds each chunk with OpenAI (`text-embedding-3-large`, 1024 dims) and
   stores the vectors in a small **custom LMDB-backed vector store**.
6. Uploads the full article text to S3, keyed by UUID.
7. At query time, runs BM25 (computed with a hand-written SQL query, not a
   library) and semantic search (cosine similarity over the LMDB vectors) in
   parallel, then fuses the two rankings with **Reciprocal Rank Fusion**.
8. Serves results over a FastAPI API; a React/Tailwind frontend lets you
   search and read the full article.

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion["Ingestion pipeline (offline, batch)"]
        A[Playwright scraper] --> B[GPT-4o-mini translation]
        B --> C[Clean + chunk\ntiktoken-aware splitter]
        C --> D[spaCy lemmatize\n+ build inverted index]
        C --> E[OpenAI embeddings\ntext-embedding-3-large]
        D --> PG[(Postgres\nmetadata + inverted index)]
        E --> LMDB[(LMDB\nvector store)]
        C --> S3[(S3\nfull article text)]
    end

    subgraph Query["Query pipeline (FastAPI)"]
        Q[User query] --> BM25[BM25 scoring\nraw SQL over Postgres]
        Q --> SEM[Semantic search\ncosine similarity over LMDB]
        BM25 --> RRF[Reciprocal Rank Fusion]
        SEM --> RRF
        RRF --> RES[Ranked, de-duplicated results]
    end

    PG -.-> BM25
    LMDB -.-> SEM
    S3 -.-> ART[Full article content on click]

    UI[React + Tailwind UI] -->|POST /search| Q
    UI -->|GET /article/uuid| ART
```

## Why this is interesting (technically)

- **BM25 is hand-written SQL**, not a library call — see
  [`backend/database/extract_data.py`](backend/database/extract_data.py) for
  the full IDF/TF-with-length-normalization query running against the
  `term_dictionary` / `inverted_index` / `article_chunks` tables defined in
  [`backend/database/models.py`](backend/database/models.py).
- **The vector store is hand-rolled**, too — see
  [`backend/vector_processing/vector_space.py`](backend/vector_processing/vector_space.py):
  a thin LMDB wrapper storing raw float32 vectors keyed by a sequential
  index, with L2 normalization done in numpy.
- **Chunk size is token-aware**, not a fixed character count — see
  [`backend/text_processing/chunking.py`](backend/text_processing/chunking.py):
  it samples the text's actual chars-per-token ratio with `tiktoken` before
  deciding the split size.
- **Rank fusion** combines the two independently-scored result sets with
  RRF (`1 / (k + rank)`, `k = 60`) — see
  [`backend/search/engine.py`](backend/search/engine.py).

## Tech stack

| Layer            | Tools                                                          |
| ----------------- | -------------------------------------------------------------- |
| Scraping           | Playwright, BeautifulSoup, httpx                                |
| Translation        | OpenAI GPT-4o-mini                                              |
| Text processing    | spaCy (`ru_core_news_sm`), LangChain text splitters, tiktoken   |
| Keyword search     | Hand-written BM25 in raw SQL over PostgreSQL                    |
| Semantic search    | OpenAI `text-embedding-3-large`, custom LMDB vector store, numpy |
| Metadata storage   | PostgreSQL via SQLAlchemy                                       |
| Content storage    | AWS S3 (article text as Markdown)                                |
| API                | FastAPI                                                         |
| Frontend           | React 18, TypeScript, Vite, Tailwind CSS                        |

## Repo layout

```
frontend/   Vite + React 18 + TypeScript + Tailwind search UI
backend/
  data_mining/        Playwright scraper, GPT-4o-mini translation
  text_processing/     cleaning, chunking, lemmatization
  vector_processing/    OpenAI embeddings + the LMDB vector store
  database/             SQLAlchemy models, hand-written BM25 SQL
  vault_formating/       S3 upload/fetch of full article text
  search/                BM25 + semantic search, RRF fusion
  data_pipeline.py       orchestrates ingestion end to end
  main.py                 FastAPI app (/search, /article/{uuid})
```

## Running it yourself

The devcontainer (`.devcontainer/`) installs Node, Python 3.12, spaCy's
Russian model, and the AWS/GitHub CLIs automatically. In GitHub Codespaces:
**Code → Codespaces → Create codespace on main**.

```bash
cd frontend && npm run dev                          # http://localhost:5173
cd backend  && uvicorn main:app --reload --port 8000
```

The backend needs these environment variables (`backend/.env` locally, or
Codespaces secrets):

| Variable         | Used for                                     |
| ---------------- | --------------------------------------------- |
| `DB_URL`         | PostgreSQL connection string                  |
| `OPENAI_API_KEY` | Query-time embeddings for semantic search     |
| `API_KEY`        | OpenAI key used by the scraper/translator     |
| `S3_BUCKET_NAME` | Bucket holding full article text              |
| `AWS_REGION`     | Region for the S3 bucket                      |

You'll also need a Postgres database (with the schema from
`backend/database/models.py`) and a populated `embeddings_db/` LMDB
directory — both are built by running `backend/data_pipeline.py` against a
scraped dataset. The full 599-article dataset used for this project's demo
is included at [`frontend/articles_with_content.json`](frontend/articles_with_content.json).

Playwright browsers (only needed if you want to run the scraper yourself)
aren't installed by default:

```bash
python -m playwright install --with-deps chromium
```

## Known limitations

This was built solo, end to end, to learn how these pieces fit together —
it isn't productionized. A few known rough edges: no auth on the API, no
tests, S3/Postgres credentials must be supplied by whoever runs it, and the
frontend assumes the backend is always reachable at `localhost:8000`.
