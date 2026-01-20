# MedHelp Backend

Production-grade Django REST Framework backend for MedHelp, an AI-powered healthcare application for lung X-ray report analysis.

## Features

- 🔐 **Secure Authentication** - JWT-based auth with refresh token rotation and blacklisting
- 📄 **Report Management** - Upload, process, and analyze lung X-ray reports (PDF/image)
- 🤖 **AI Analysis** - Gemini-powered analysis with RAG-based contextual Q&A
- 🔍 **Vector Search** - pgvector for semantic similarity search
- 📊 **PDF Reports** - Professional medical report generation
- 🛡️ **HIPAA-Focused** - Object-level permissions, PHI-safe logging, security headers
- 📖 **API Documentation** - OpenAPI 3.0 with Swagger UI and ReDoc

## Tech Stack

- **Framework**: Django 5.2.10 + Django REST Framework
- **Authentication**: djangorestframework-simplejwt with Argon2 password hashing
- **Database**: PostgreSQL 15+ with pgvector (SQLite fallback for development)
- **AI Provider**: Google Gemini API
- **Background Tasks**: Celery with Redis
- **Documentation**: drf-spectacular

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+ (production) or SQLite (development)
- Redis (for Celery)
- Tesseract OCR (optional, for scanned PDFs)

### Installation

```bash
# Clone the repository
cd /home/crazyanonymous/Documents/medhelp/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your settings (especially GEMINI_API_KEY)

# Create database tables
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

### Environment Variables

Key environment variables (see `.env.example` for complete list):

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | Required |
| `DEBUG` | Debug mode | `True` |
| `GEMINI_API_KEY` | Google Gemini API key | Required |
| `DATABASE_URL` | Database connection URL | `sqlite:///db.sqlite3` |
| `CELERY_BROKER_URL` | Redis URL for Celery | `redis://localhost:6379/0` |

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | Register new user |
| POST | `/api/auth/login/` | Login and get tokens |
| POST | `/api/auth/logout/` | Logout (blacklist token) |
| POST | `/api/auth/refresh/` | Refresh access token |
| POST | `/api/auth/password/change/` | Change password |

### User Profile

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/users/me/` | Get current user profile |
| PATCH | `/api/users/me/` | Update profile |

### Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/reports/upload/` | Upload X-ray report |
| GET | `/api/reports/` | List user's reports |
| GET | `/api/reports/{id}/` | Get report details |
| GET | `/api/reports/{id}/status/` | Get processing status |
| GET | `/api/reports/{id}/download/` | Download PDF report |
| DELETE | `/api/reports/{id}/delete/` | Delete report |

### AI Analysis

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/ai/analyze/{report_id}/` | Generate AI analysis |
| POST | `/api/ai/ask/{report_id}/` | Ask question about report |
| GET | `/api/ai/analysis/{report_id}/` | Get existing analysis |
| GET | `/api/ai/questions/{report_id}/` | Get Q&A history |

### Documentation

| Endpoint | Description |
|----------|-------------|
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |
| `/api/schema/` | OpenAPI schema |

## Project Structure

```
backend/
├── config/                 # Django project configuration
│   ├── settings/
│   │   ├── base.py        # Base settings
│   │   ├── development.py # SQLite, debug mode
│   │   └── production.py  # PostgreSQL, security
│   ├── urls.py            # Root URL configuration
│   └── celery.py          # Celery configuration
├── apps/
│   ├── core/              # Shared utilities
│   │   ├── exceptions.py  # Global error handling
│   │   ├── permissions.py # Object-level permissions
│   │   ├── throttling.py  # Rate limiting
│   │   └── middleware.py  # Security middleware
│   ├── users/             # User management
│   │   ├── models.py      # Custom User model
│   │   ├── views.py       # Auth & profile endpoints
│   │   └── serializers.py
│   ├── reports/           # Report management
│   │   ├── models.py      # XRayReport, AIAnalysis, etc.
│   │   ├── views.py       # Report CRUD endpoints
│   │   ├── services.py    # Processing logic
│   │   ├── tasks.py       # Celery tasks
│   │   └── pdf_generator.py
│   ├── rag_engine/        # RAG implementation
│   │   ├── embeddings.py  # Embedding service
│   │   ├── chunking.py    # Text chunking
│   │   ├── retrieval.py   # Vector search
│   │   ├── generator.py   # Answer generation
│   │   ├── parsers.py     # PDF/image parsing
│   │   └── gemini_client.py
│   └── ai_adapter/        # Medical AI layer
│       ├── prompts.py     # Medical-safe prompts
│       ├── services.py    # AI orchestration
│       ├── validators.py  # Safety checks
│       └── views.py       # AI endpoints
└── tests/                 # Test suite
```

## RAG Implementation

The RAG (Retrieval-Augmented Generation) system is adapted from the EDTREX NotebookLM implementation:

1. **Document Ingestion**
   - Parse PDF/image files
   - Extract text (with OCR support)
   - Chunk into overlapping segments
   - Generate embeddings

2. **Retrieval**
   - Hybrid scoring: 70% vector similarity + 30% keyword overlap
   - Neighbor expansion for context
   - Report-scoped isolation

3. **Generation**
   - Medical-safe system prompts
   - Inline citations
   - Mandatory disclaimers

## Database Setup

### Development (SQLite)

Default development settings use SQLite with JSON-based vector storage:

```python
# config/settings/development.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
USE_PGVECTOR = False
```

### Production (PostgreSQL + pgvector)

```bash
# Install pgvector extension
CREATE EXTENSION vector;

# Set DATABASE_URL in .env
DATABASE_URL=postgresql://user:password@localhost:5432/medhelp_db
```

## Running Background Tasks

```bash
# Start Redis (if not running)
redis-server

# Start Celery worker
celery -A config worker -l info

# Optional: Start Celery beat for periodic tasks
celery -A config beat -l info
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=apps --cov-report=html

# Run specific test file
pytest tests/test_auth.py -v

# Run tests matching pattern
pytest -k "test_login" -v
```

## Security Features

- **JWT Authentication** with token rotation and blacklisting
- **Argon2 Password Hashing** (industry-leading)
- **Object-Level Permissions** - users can only access their own data
- **Rate Limiting** - separate limits for auth, upload, and AI endpoints
- **PHI-Safe Logging** - sensitive data redacted from logs
- **Security Headers** - CSP, X-Frame-Options, etc.
- **Secure File Uploads** - validated types, size limits

## AI Safety

All AI responses include:

- **Cautious Language** - "may indicate", "could suggest"
- **No Diagnoses** - educational observations only
- **Mandatory Disclaimers** - always recommend professional consultation
- **Input Validation** - sanitized questions
- **Output Validation** - definitive language softened

## Switching AI Providers

To use a different AI provider:

1. Create a new client in `apps/rag_engine/` (e.g., `anthropic_client.py`)
2. Implement the same interface as `GeminiClient`
3. Update `apps/rag_engine/generator.py` to use your client
4. Add new environment variables as needed

## License

Proprietary - All rights reserved.

## Support

For issues and feature requests, please contact the development team.
