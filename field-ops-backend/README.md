# Field Operations System - Backend

Production-ready FastAPI backend for agricultural and forestry field operations management, powered by Azure OpenAI for intelligent SOP matching and recommendation generation.

## Features

- **Intelligent SOP Matching**: Uses Azure OpenAI embeddings and cosine similarity to match field observations with relevant Standard Operating Procedures
- **Validated Citations**: All recommendations include exact citations with character-level validation
- **Regional Filtering**: Filters SOPs by region and crop/forest type
- **Fallback Mechanism**: Automatic fallback to sentence extraction if LLM fails
- **RESTful API**: Clean, documented endpoints for Angular frontend integration
- **In-Memory Vector Store**: Fast similarity search with precomputed embeddings

## Architecture

```
field-ops-backend/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application and endpoints
│   ├── models.py            # Pydantic data models
│   ├── config.py            # Configuration management
│   ├── vector_store.py      # Embedding generation and similarity search
│   ├── recommender.py       # LLM-based recommendation generation
│   └── data/
│       └── sops.json        # SOP dataset
├── requirements.txt
├── .env.example
└── README.md
```

## Prerequisites

- Python 3.10 or higher
- Azure OpenAI account with:
  - Embedding model deployment (text-embedding-3-large)
  - LLM deployment (gpt-4 or gpt-4o)
- pip package manager

## Installation

1. **Clone and navigate to backend directory**

   ```bash
   cd field-ops-backend
   ```

2. **Create virtual environment**

   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   ```bash
   # Copy example file
   cp .env.example .env

   # Edit .env with your Azure credentials
   ```

5. **Update .env file**
   ```env
   AZURE_OPENAI_API_KEY=your_actual_key_here
   AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   AZURE_EMBEDDING_DEPLOYMENT=text-embedding-3-large
   AZURE_LLM_DEPLOYMENT=gpt-4
   ```

## Running the Server

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload

# Production mode
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The API will be available at: `http://localhost:8000`

Interactive API documentation: `http://localhost:8000/docs`

## API Endpoints

### 1. POST /field-note

Submit field observation and get matched SOPs

**Request:**

```json
{
  "observation": "Several pine trees have fallen after yesterday's storm",
  "region": "India",
  "crop_type": "Pine plantation"
}
```

**Response:**

```json
{
  "note_id": "uuid",
  "matches": [
    {
      "id": "SOP-0001",
      "title": "Storm Damage Assessment Protocol — Pine plantation",
      "domain": "Forestry",
      "category": "Storm & damage assessment",
      "region": "India",
      "crop_or_forest_type": "Pine plantation",
      "relevance_score": 87.5,
      "evidence_snippet": "Safety First: Before entering any storm-damaged area...",
      "char_start": 0,
      "char_end": 150
    }
  ]
}
```

### 2. GET /recommendation

Generate actionable recommendations

**Request:**

```
GET /recommendation?note_id=uuid&doc_id=SOP-0001
```

**Response:**

```json
{
  "recommendation_id": "uuid",
  "doc_id": "SOP-0001",
  "bullets": [
    {
      "text": "Before entering any storm-damaged area, ensure all personnel are wearing appropriate PPE",
      "char_start": 14,
      "char_end": 104
    }
  ],
  "citations": [
    {
      "bullet_index": 0,
      "quoted_text": "Before entering any storm-damaged area...",
      "source_char_range": [14, 104],
      "confidence": "high"
    }
  ],
  "fallback_used": false,
  "generated_at": "2026-02-11T10:30:00Z"
}
```

### 3. GET /sops

List and filter SOPs

**Request:**

```
GET /sops?region=India&domain=Forestry&limit=10
```

**Response:**

```json
{
  "total": 2,
  "sops": [...],
  "filters_available": {
    "regions": ["India"],
    "domains": ["Forestry", "Agriculture"],
    "categories": ["Storm & damage assessment", "Pest management"],
    "crop_types": ["Pine plantation", "Teak plantation", "Rice", "Wheat", "Cotton"]
  }
}
```

### 4. GET /map-state

Get plot data for map visualization

**Request:**

```
GET /map-state?plot_id=PLOT-001
```

**Response:**

```json
{
  "plots": [
    {
      "plot_id": "PLOT-001",
      "name": "North Pine Forest",
      "region": "India",
      "crop_type": "Pine plantation",
      "coordinates": {
        "latitude": 28.6139,
        "longitude": 77.2090
      },
      "hectares": 45.5,
      "last_observation": {...},
      "active_recommendation": {...}
    }
  ]
}
```

## Citation Validation

The system enforces strict citation validation:

```python
# Every citation is validated
assert sop_text[char_start:char_end] == quoted_text
```

Invalid citations are automatically rejected. The system will fallback to sentence extraction if LLM produces invalid citations.

## Startup Process

1. **Load SOP Documents**: Reads `app/data/sops.json`
2. **Generate Embeddings**: Precomputes embeddings for all SOP texts using Azure OpenAI
3. **Initialize Vector Store**: Stores embeddings for fast cosine similarity search
4. **Create Mock Plots**: Initializes sample plot data for map visualization
5. **Start API Server**: Accepts requests on configured port

**Note**: Initial startup may take 30-60 seconds while embeddings are computed.

## Adding New SOPs

Add new documents to `app/data/sops.json`:

```json
{
  "id": "SOP-0006",
  "title": "Your SOP Title",
  "region": "India",
  "domain": "Agriculture",
  "crop_or_forest_type": "Wheat",
  "category": "Fertilization",
  "keywords": ["wheat", "fertilizer", "nutrients"],
  "text": "Full SOP document text here..."
}
```

Restart the server to recompute embeddings.

## Development

### Run tests

```bash
pytest
```

### Check code quality

```bash
# Type checking
mypy app/

# Linting
flake8 app/

# Formatting
black app/
```

## Troubleshooting

**Embeddings fail to generate:**

- Verify Azure OpenAI credentials in `.env`
- Check deployment names match your Azure resource
- Ensure API key has proper permissions

**No SOPs match field note:**

- Verify region and crop_type filters match SOP data
- Check SOP data file is properly formatted JSON
- Review observation text for relevance

**Recommendations timeout:**

- Increase `RECOMMENDATION_TIMEOUT` in `.env`
- Check Azure OpenAI service availability
- Verify LLM deployment name is correct

## Production Deployment

1. Set environment variables in production environment
2. Use production ASGI server: `gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker`
3. Configure reverse proxy (nginx/Apache)
4. Enable HTTPS
5. Set appropriate CORS origins
6. Implement rate limiting
7. Add monitoring and logging

## License

Proprietary - All rights reserved

## Support

For issues or questions, contact the development team.
