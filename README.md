# Multi-Tenant Document Management Platform

A production-ready, multi-tenant document management platform built with **FastAPI**, **PostgreSQL + pgvector**, **Redis**, **Celery**, and **Gemini AI** for semantic search.

---

## Architecture Overview

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Client /   │────▶│   FastAPI    │────▶│  PostgreSQL  │
│   API User   │     │   (async)    │     │  + pgvector  │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                     ┌──────▼───────┐     ┌──────────────┐
                     │    Redis     │────▶│Celery Worker │
                     │  (broker)    │     │(embeddings)  │
                     └──────────────┘     └──────┬───────┘
                                                 │
                                          ┌──────▼───────┐
                                          │  Gemini API  │
                                          │ (embeddings) │
                                          └──────────────┘
```

### Components

| Service | Technology | Purpose |
|---------|-----------|---------|
| **API Server** | FastAPI (Python 3.11) | REST API with async SQLAlchemy |
| **Database** | PostgreSQL 16 + pgvector | Data storage + vector similarity search |
| **Cache/Broker** | Redis 7 | Celery message broker + result backend |
| **Worker** | Celery | Async document embedding generation |
| **Embeddings** | Gemini text-embedding-004 | 768-dimensional semantic embeddings |

---

## How Tenant Isolation Works

Every request (except `/health`, `/docs`, `/redoc`) **must** include the `X-Tenant-ID` header:

```
X-Tenant-ID: <uuid>
```

### Middleware Flow

1. **TenantMiddleware** intercepts every request
2. Validates the `X-Tenant-ID` header exists and is a valid UUID
3. Checks the tenant exists in the database
4. Returns **403** if missing or invalid
5. Injects `tenant_id` into `request.state`

### Query-Level Isolation

- A generic `TenantCRUDService` **always** filters by `tenant_id` on every query
- Route handlers receive `tenant_id` via FastAPI dependency injection
- No endpoint can access data from another tenant

---

## How to Run with Docker Compose

### Prerequisites

- Docker & Docker Compose installed
- A Gemini API key (set in `.env`)

### Step-by-Step

```bash
# 1. Clone the repository
cd backend-task

# 2. Create your environment file
cp .env.example .env

# 3. Set your Gemini API key in .env
# Edit GEMINI_API_KEY=your-key-here

# 4. Build and start all services
docker-compose up --build -d

# 5. Wait for services to be healthy (migrations run automatically)
docker-compose logs -f app

# 6. Seed the database with sample data
docker-compose exec app python seed.py

# 7. Access the API
# Swagger UI: http://localhost:8000/docs
# ReDoc:      http://localhost:8000/redoc
# Health:     http://localhost:8000/health
```

### Stopping

```bash
docker-compose down          # Stop services
docker-compose down -v       # Stop and remove volumes (reset DB)
```

---

## How to Test the APIs

After seeding, the `seed.py` script prints tenant UUIDs. Use them as the `X-Tenant-ID` header.

### Example: Create a Category

```bash
curl -X POST http://localhost:8000/categories \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: <tenant-uuid>" \
  -d '{"name": "Memos"}'
```

### Example: Create a Document

```bash
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: <tenant-uuid>" \
  -d '{
    "title": "Budget Report Q2",
    "content": "Quarterly budget analysis showing 10% cost reduction...",
    "category_id": "<category-uuid>",
    "tag_ids": ["<tag-uuid-1>", "<tag-uuid-2>"]
  }'
```

### Example: Semantic Search

```bash
curl "http://localhost:8000/search?q=revenue%20growth" \
  -H "X-Tenant-ID: <tenant-uuid>"
```

### Example: Check Job Status

```bash
curl http://localhost:8000/jobs/<job-uuid> \
  -H "X-Tenant-ID: <tenant-uuid>"
```

---

## Database Schema

### Entity Relationship

```
Tenant (1) ──── (N) User
Tenant (1) ──── (N) Category
Tenant (1) ──── (N) Tag
Tenant (1) ──── (N) Document
Tenant (1) ──── (N) Rule

Category (1) ──── (N) Document
Document (M) ──── (N) Tag          [via document_tags]
Document (1) ──── (N) RuleExecution
Document (1) ──── (N) Job
Rule     (1) ──── (N) RuleExecution
```

### Tables

| Table | Key Columns | Notes |
|-------|------------|-------|
| `tenants` | `id` (UUID PK), `name`, `created_at` | Top-level isolation boundary |
| `users` | `id`, `tenant_id` (FK), `email`, `hashed_password` | Auth-ready |
| `categories` | `id`, `tenant_id` (FK), `name` | Unique per tenant |
| `tags` | `id`, `tenant_id` (FK), `name` | Unique per tenant |
| `documents` | `id`, `tenant_id` (FK), `title`, `content`, `category_id`, `status`, `embedding` (vector(768)) | pgvector column |
| `document_tags` | `document_id`, `tag_id` | Composite PK, M2M |
| `rules` | `id`, `tenant_id` (FK), `name`, `conditions` (JSONB), `enabled` | Rule definitions |
| `rule_executions` | `id`, `document_id`, `rule_id`, `matched`, `executed_at` | Audit log |
| `jobs` | `id`, `document_id`, `status`, `retry_count` | Background task tracking |

---

## How the Rule Engine Works

When a document is created via `POST /documents`:

1. Document is saved with `status = "pending"`
2. All **enabled** rules for the tenant are fetched
3. Each rule's conditions are evaluated against the document fields
4. Results are saved to the `rule_executions` table

### Supported Operators

| Operator | Description | Example |
|----------|------------|---------|
| `equals` | Exact match (case-insensitive) | `{"field": "title", "operator": "equals", "value": "Invoice"}` |
| `contains` | Substring match (case-insensitive) | `{"field": "title", "operator": "contains", "value": "invoice"}` |
| `greater_than` | Numeric comparison | `{"field": "amount", "operator": "greater_than", "value": 1000}` |
| `less_than` | Numeric comparison | `{"field": "amount", "operator": "less_than", "value": 500}` |
| `in` | Value in list | `{"field": "status", "operator": "in", "value": ["draft", "final"]}` |

### Rule Condition Format

```json
{
  "name": "Invoice Detection",
  "conditions": [
    {"field": "title", "operator": "contains", "value": "invoice"}
  ],
  "enabled": true
}
```

Multiple conditions use **AND** logic — all must match for the rule to be considered matched.

---

## How Semantic Search Works

1. User sends `GET /search?q=<query_text>`
2. The query text is converted to a **768-dimensional embedding** using Gemini `text-embedding-004`
3. pgvector performs **cosine similarity** search against all document embeddings for the current tenant
4. Results are returned ordered by similarity score (highest first)

### Embedding Pipeline

- When a document is created, a **Celery background task** is queued
- The worker generates the embedding via Gemini API
- The embedding is stored in the `embedding` column (pgvector `vector(768)`)
- Documents without embeddings (status ≠ completed) are excluded from search
- Failed tasks are retried up to 3 times

### Response Format

```json
{
  "success": true,
  "data": [
    {"id": "...", "title": "...", "content": "...", "similarity": 0.9234}
  ],
  "meta": {"page": 1, "limit": 10, "total": 5}
}
```

---

## API Endpoints Summary

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check (no tenant required) |
| `POST` | `/categories` | Create category |
| `GET` | `/categories` | List categories (paginated) |
| `GET` | `/categories/{id}` | Get category |
| `PUT` | `/categories/{id}` | Update category |
| `DELETE` | `/categories/{id}` | Delete category |
| `POST` | `/tags` | Create tag |
| `GET` | `/tags` | List tags (paginated) |
| `GET` | `/tags/{id}` | Get tag |
| `PUT` | `/tags/{id}` | Update tag |
| `DELETE` | `/tags/{id}` | Delete tag |
| `POST` | `/documents` | Create document (triggers rules + embedding job) |
| `GET` | `/documents` | List documents (filter by status, category) |
| `GET` | `/documents/{id}` | Get document |
| `PUT` | `/documents/{id}` | Update document |
| `DELETE` | `/documents/{id}` | Delete document |
| `POST` | `/rules` | Create rule |
| `GET` | `/rules` | List rules (filter by enabled) |
| `GET` | `/rules/{id}` | Get rule |
| `PUT` | `/rules/{id}` | Update rule |
| `DELETE` | `/rules/{id}` | Delete rule |
| `GET` | `/jobs/{id}` | Get job status |
| `GET` | `/search?q=...` | Semantic search |

All list endpoints support `?page=`, `?limit=`, and `?sort=` parameters.

---

## Tech Stack

- **Python 3.11** + **FastAPI** (async)
- **SQLAlchemy 2.0** (async ORM with mapped columns)
- **PostgreSQL 16** + **pgvector** (vector similarity)
- **Redis 7** (Celery broker)
- **Celery 5** (background workers)
- **Pydantic v2** (validation & serialization)
- **Gemini text-embedding-004** (768-dim embeddings)
- **Alembic** (database migrations)
- **Docker Compose** (orchestration)
