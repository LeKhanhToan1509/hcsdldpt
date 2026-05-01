# Fish Feature Search System

A system for fish image similarity search using various feature extraction methods.

## Project Structure

```
.
├── be/                     # Backend (FastAPI)
│   ├── main.py            # FastAPI application
│   ├── db.py              # PostgreSQL + pgvector database
│   ├── preprocess.py      # Image preprocessing (GrabCut, PCA)
│   ├── api/               # API routes
│   │   ├── features.py    # Feature extraction API
│   │   └── search.py      # Similarity search API
│   └── features/          # Feature extractors
│       ├── base.py        # Base extractor class
│       ├── main.py        # Build database script
│       └── histogram/     # RGB Histogram feature
│           ├── extractor.py
│           └── README.md
├── fe/                     # Frontend (React + Vite)
│   └── src/
│       ├── pages/         # Page components
│       ├── components/    # UI components
│       └── api/           # API client
└── fish/                   # Fish images directory
```

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL with pgvector extension

### Database Setup

```sql
CREATE DATABASE fish_db;
\c fish_db
CREATE EXTENSION vector;
```

### Backend

```bash
cd be
pip install -r requirements.txt

# Copy and edit .env
cp .env.example .env

# Build feature database
python -m features.main

# Run API server
python main.py
```

API will be available at http://localhost:8000

### Frontend

```bash
cd fe
npm install
npm run dev
```

Frontend will be available at http://localhost:5173

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/features | List all feature types |
| GET | /api/features/{type} | Get feature info + README |
| POST | /api/features/{type}/extract | Extract features from image |
| POST | /api/search | Search similar images |
| GET | /api/search/image/{filename} | Get image file |

## Features

### Histogram (RGB 3-Parts)

Divides fish image into 3 parts (Head 25%, Body 50%, Tail 25%) and computes RGB histogram for each part.

- **Dimension**: 144 (3 parts x 16 bins x 3 channels)
- **Preprocessing**: GrabCut background removal, PCA axis alignment
- **Search**: pgvector cosine similarity

## Adding New Features

1. Create folder in `be/features/your_feature/`
2. Create `extractor.py` extending `BaseFeatureExtractor`
3. Create `README.md` with documentation
4. Register in `be/features/__init__.py`
5. Rebuild database: `python -m features.main --features your_feature`
