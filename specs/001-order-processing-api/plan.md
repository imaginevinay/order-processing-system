# Implementation Plan: Order Processing API

**Branch**: `001-order-processing-api` | **Date**: 2026-05-15 | **Spec**: [specs/001-order-processing-api/spec.md](specs/001-order-processing-api/spec.md)

**Input**: Feature specification from `/specs/001-order-processing-api/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/plan-template.md` for the execution workflow.

## Summary

Build an asynchronous e-commerce Order Processing API using Python 3.12+, FastAPI, SQLAlchemy (async mode), SQLite via aiosqlite, and APScheduler. Architecture: Layered — routers handle HTTP, services contain business logic, models define the data layer. Fully async, no blocking I/O. Implements 6 API endpoints with strict state machine enforcement and background scheduler for order promotion.

## Technical Context

**Language/Version**: Python 3.12+

**Primary Dependencies**: FastAPI 0.115.0+, SQLAlchemy 2.0.35+ (async), aiosqlite 0.20.0+, APScheduler 3.10.4+, pytest 8.3.3+, pytest-asyncio 0.24+, httpx 0.27.2+

**Storage**: SQLite via aiosqlite (async non-blocking)

**Testing**: pytest + pytest-asyncio (async test runner)

**Target Platform**: Linux/Windows server (ASGI via Uvicorn)

**Project Type**: Web service (REST API)

**Performance Goals**: 100 orders/second creation throughput

**Constraints**: Fully async (no blocking I/O), state machine integrity (PENDING→PROCESSING→SHIPPED→DELIVERED, CANCELLED from PENDING only), scheduler-driven PENDING→PROCESSING transitions

**Scale/Scope**: E-commerce order processing system with background job scheduling

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

✅ **Async-First (Non-Negotiable)**: All code will be async with no blocking I/O. Uses aiosqlite, async SQLAlchemy, async APScheduler.

✅ **State Machine Integrity**: Strict enforcement of order status transitions. No deviations permitted.

✅ **Scheduler-Driven Transitions (Non-Negotiable)**: PENDING→PROCESSING only via APScheduler background job.

✅ **Semantic HTTP Status Codes**: All endpoints return correct 201, 200, 400, 404, 422 codes.

✅ **Data Integrity**: UUID4 PKs, cascade deletes, ISO 8601 timestamps.

✅ **Layered Architecture Separation**: Routers (HTTP) → Services (logic) → Models (data).

✅ **Testing Discipline (Non-Negotiable)**: Comprehensive tests for state machine, scheduler, API, integration, concurrency.

✅ **Technology Stack (Locked)**: All dependencies match constitution requirements.

**Gates**: All pass. No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-order-processing-api/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
order-processing-system/
├── pyproject.toml             # Pytest configuration
├── requirements.txt           # Python dependencies
├── app/
│   ├── __init__.py
│   ├── config.py              # Environment-based configuration
│   ├── database.py            # Async SQLAlchemy engine & session setup
│   ├── main.py                # FastAPI app, lifespan events, router registration
│   ├── models.py              # SQLAlchemy ORM models (Order, OrderItem)
│   ├── schemas.py             # Pydantic request/response schemas
│   ├── jobs/
│   │   ├── __init__.py
│   │   └── scheduler.py       # APScheduler background job (promote PENDING → PROCESSING)
│   ├── routers/
│   │   ├── __init__.py
│   │   └── orders.py          # API route definitions
│   └── services/
│       ├── __init__.py
│       └── order_service.py   # Business logic & state machine transitions
└── tests/
    ├── __init__.py
    ├── conftest.py            # Test fixtures (in-memory DB, async client)
    ├── test_orders.py         # API endpoint tests (14 test cases)
    └── test_scheduler.py      # Scheduler/promotion logic tests (2 test cases)
```

## Phase 0: Outline & Research

### Technical Context Resolution

**Resolved Items**:
- Language/Version: Python 3.12+ (constitution requirement)
- Dependencies: All locked to constitution versions
- Storage: SQLite via aiosqlite (async non-blocking)
- Testing: pytest + pytest-asyncio (async support)
- Platform: Server ASGI (Uvicorn)
- Project Type: REST API web service
- Performance: 100 ops/sec (constitution goal)
- Constraints: Async-first, state machine, scheduler-driven
- Scale: E-commerce order processing

**NEEDS CLARIFICATION**: None identified. All technical details provided in user input.

### Research Findings

**Decision**: Use layered architecture with FastAPI routers, service layer for business logic, and SQLAlchemy async models.

**Rationale**: Aligns with constitution's layered separation principle. FastAPI provides async-native routing, SQLAlchemy async supports non-blocking DB operations.

**Alternatives Considered**: Synchronous FastAPI (rejected due to blocking I/O violation), Django (rejected due to sync-first architecture).

**Decision**: APScheduler BackgroundScheduler with asyncio.run wrapper for async job functions.

**Rationale**: APScheduler supports background jobs, asyncio.run ensures async compatibility.

**Alternatives Considered**: Celery (overkill for simple scheduling), cron jobs (not integrated with app lifecycle).

**Decision**: Pydantic v2 with from_attributes for schema validation and serialization.

**Rationale**: Modern validation, automatic ORM-to-schema conversion.

**Alternatives Considered**: Pydantic v1 (deprecated), manual schema mapping (error-prone).

## Phase 1: Design & Contracts

### Data Model

**Order Entity**:
- id: UUID4 (primary key)
- customer_name: String (1-255 chars)
- status: Enum (PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED)
- total_amount: Float (calculated from items)
- created_at: Timestamp (auto)
- updated_at: Timestamp (auto-update)
- Relationship: One-to-many with OrderItem (eager-loaded via selectin)

**OrderItem Entity**:
- id: Autoincrement integer (primary key)
- order_id: UUID4 (foreign key, cascade delete)
- product_name: String
- quantity: Integer (≥1)
- unit_price: Float (≥0)

**Relationships**: Order.items (eager-loaded), OrderItem.order (backref)

### Interface Contracts

**Health Endpoint**:
- GET /health
- Response: 200 {"status": "ok"}

**Create Order**:
- POST /orders/
- Request: {"customer_name": string, "items": [{"product_name": string, "quantity": int ≥1, "unit_price": float ≥0}]}
- Response: 201 OrderResponse | 422 ValidationError

**Get Order**:
- GET /orders/{order_id}
- Response: 200 OrderResponse | 404 NotFound

**List Orders**:
- GET /orders/?status=STATUS
- Response: 200 [OrderResponse]

**Update Status**:
- PATCH /orders/{order_id}/status
- Request: {"status": "SHIPPED"|"DELIVERED"}
- Response: 200 OrderResponse | 400 BadRequest

**Cancel Order**:
- POST /orders/{order_id}/cancel
- Response: 200 OrderResponse | 400 BadRequest

### Quickstart Guide

1. Install dependencies: `pip install -r requirements.txt`
2. Run app: `uvicorn app.main:app --reload`
3. Health check: `curl http://localhost:8000/health`
4. Create order: `curl -X POST http://localhost:8000/orders/ -H "Content-Type: application/json" -d '{"customer_name": "John Doe", "items": [{"product_name": "Widget", "quantity": 2, "unit_price": 10.0}]}'`
5. List orders: `curl http://localhost:8000/orders/`

## Phase 2: Implementation Planning

**Ready for /speckit.tasks command to generate actionable tasks.md**
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
