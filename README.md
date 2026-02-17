# Multi-Vendor Inventory Management Backend

Production-ready FastAPI backend for multi-vendor inventory with Purchase Order workflow, PostgreSQL, and SQLAlchemy 2.0 (async).

## Features

- **Items & Vendors**: CRUD for stock items (with unique SKU) and vendors
- **Vendor approval**: Link items to vendors with a unit cost; orders are allowed only from approved vendor–item pairs
- **Purchase Orders**: Create POs with line items; validate vendor–item links; on status **Completed**, `total_stock` is incremented automatically
- **REST API**: Pydantic v2 validation, dependency-injected DB session, clear error handling
- **Role-based permissions**: Owner, Purchasing, Warehouse, Sales Clerk with dependency-based access control

## Tech Stack

- **Framework**: FastAPI
- **ORM**: SQLAlchemy 2.0 (AsyncSession)
- **DB**: PostgreSQL (async driver: asyncpg)
- **Validation**: Pydantic v2

## Project Structure

```
app/
├── main.py              # App factory, lifespan, route registration
├── config.py            # Settings (e.g. DATABASE_URL)
├── database.py          # Async engine, session factory, Base
├── dependencies.py      # get_db() for DI
├── permissions.py       # Role enum, get_current_role, require_can_* dependencies
├── models/              # SQLAlchemy models
│   ├── item.py
│   ├── vendor.py
│   ├── item_vendor.py   # Item–Vendor many-to-many + unit_cost
│   ├── purchase_order.py
│   └── po_line_item.py
├── schemas/             # Pydantic request/response
├── crud/                # Business logic & DB operations
└── api/routes/          # Items, vendors, orders, reports
```

## Setup

1. **Create a virtual environment and install dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **PostgreSQL**

   - Run PostgreSQL locally or in Docker.
   - Create a database, e.g. `inventory_db`.

3. **Environment**

   - Copy `.env.example` to `.env` and set `DATABASE_URL`:

   ```bash
   cp .env.example .env
   ```

   Example `.env`:

   ```
   DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/inventory_db
   DEBUG=false
   ```

4. **Run the API**

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   - Docs: http://localhost:8000/docs  
   - Health: http://localhost:8000/health  

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST   | `/api/items/` | Create item |
| GET    | `/api/items/` | List items |
| GET    | `/api/items/{item_id}` | Get item |
| PATCH  | `/api/items/{item_id}` | Update item |
| POST   | `/api/items/{item_id}/link-vendor/` | Approve vendor for item (set unit cost) |
| GET    | `/api/items/{item_id}/suppliers` | List approved vendors for item |
| POST   | `/api/vendors/` | Create vendor |
| GET    | `/api/vendors/` | List vendors |
| GET    | `/api/vendors/{vendor_id}` | Get vendor |
| PATCH  | `/api/vendors/{vendor_id}` | Update vendor |
| POST   | `/api/orders/` | Create PO (validates vendor–item links) |
| GET    | `/api/orders/` | List POs (summary) |
| GET    | `/api/orders/{order_id}` | Get PO with line items |
| PATCH  | `/api/orders/{order_id}/status` | Update status (Completed → increment stock) |
| GET    | `/api/reports/profits` | Profit/cost report (Owner, Purchasing only) |

### Role-based permissions

Every API request (except `/health`) must send the **`X-User-Role`** header with one of: `Owner`, `Purchasing`, `Warehouse`, `SalesClerk` (or `Sales Clerk`). Missing or invalid role returns **403 Forbidden**.

| Role | Can add vendors / link vendor to item / create PO? | Can change stock (e.g. complete PO)? | Can see profits report? |
|------|----------------------------------------------------|--------------------------------------|--------------------------|
| **Owner** | Yes | Yes | Yes |
| **Purchasing** | Yes | No | Yes |
| **Warehouse** | No | Yes | No |
| **Sales Clerk** | No | No | No |

- **Add vendors**: `POST /api/vendors/`, `POST /api/items/{id}/link-vendor/`, `POST /api/orders/`, `PATCH /api/vendors/{id}` (Owner, Purchasing).
- **Change stock**: `PATCH /api/orders/{id}/status` (Owner, Warehouse).
- **See profits**: `GET /api/reports/profits` (Owner, Purchasing). Returns total spend from completed POs and per-vendor breakdown.

### Business Rules

- **Link before order**: Use `POST /api/items/{item_id}/link-vendor/` with `vendor_id` and `unit_cost`. Creating an order with an item–vendor pair that is not linked returns **400 Bad Request**.
- **Stock on completion**: When an order’s status is updated to **Completed** via `PATCH /api/orders/{order_id}/status`, `total_stock` for each line item’s product is increased by that line’s quantity.

## Testing

Tests use **pytest** with **pytest-asyncio** and **httpx**. The test database is in-memory SQLite (`sqlite+aiosqlite`), so no PostgreSQL is required to run tests.

```bash
pip install -r requirements.txt
pytest tests/ -v
```

- **Unit tests** (`tests/unit/`): Pydantic schemas (validation), permission logic (roles, 403), and CRUD with an async session.
- **Integration tests** (`tests/integration/`): Full API flows with `AsyncClient`, including health, role-based 403s, items/vendors/orders CRUD, link-vendor, PO create/complete, and stock increment.

Use `X-User-Role` in request headers for any `/api` endpoint (see Role-based permissions above).

## Logging

Logging is **structured (JSON)**, with **severity levels** (DEBUG, INFO, WARNING, ERROR, CRITICAL), a **trace ID** per request, **redaction** of sensitive data, and optional **append-only file** output for audit.

- **Structured format**: Every log line is JSON so you can search, filter, and analyze (e.g. in Elasticsearch, Datadog).
- **Severity**: Each event has a `severity` field; set `LOG_LEVEL` to reduce noise (e.g. `INFO` in production).
- **Trace ID**: Each request gets a unique `trace_id` (or use `X-Trace-ID` to pass your own). It is added to every log event and returned in the response header `X-Trace-ID` so you can follow a request across the system.
- **Security (immutability)**: If `LOG_FILE` is set, logs are written **append-only** to that path (no in-place edits). For full tamper-proof guarantees, ship logs to a dedicated audit/SIEM system.
- **Privacy**: Sensitive keys (e.g. `password`, `token`, `authorization`, `credit_card`) and card-number-like patterns are automatically redacted to `[REDACTED]`.

Configure via env: `LOG_LEVEL=INFO`, optional `LOG_FILE=logs/app.json`. Use `get_logger(__name__)` from `app.logging_config` in your code; the trace ID is injected automatically for requests.

## Design Notes

- **Dependency injection**: `get_db()` in `dependencies.py` provides `AsyncSession`; commit on success, rollback on exception.
- **Error handling**: Missing resources → 404; duplicate SKU or invalid vendor–item → 400; messages are explicit.
- **Type hints**: Used across models, schemas, CRUD, and routes.
