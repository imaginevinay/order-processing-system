# Order Processing System

A compact asynchronous FastAPI service for order lifecycle management with scheduler-driven state transitions and SQLite persistence.

## What it Does

- Creates orders with customer info and line items
- Persists data using async SQLAlchemy + SQLite
- Uses APScheduler to promote `PENDING` orders to `PROCESSING` every 5 mins (configurable)
- Allows manual transitions:
  - `PROCESSING -> SHIPPED`
  - `SHIPPED -> DELIVERED`
- Allows canceling only while an order is `PENDING`

## Key Concepts

- `OrderStatus`: `PENDING`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`
- `PENDING -> PROCESSING` is scheduler-only
- `PENDING -> CANCELLED` is allowed via cancel endpoint
- `DELIVERED` and `CANCELLED` are terminal states

## Project Layout

- `app/config.py` — environment-driven settings
- `app/database.py` — async SQLAlchemy engine and session
- `app/main.py` — FastAPI app startup and routes
- `app/models.py` — DB models for orders and items
- `app/schemas.py` — Pydantic request/response schemas
- `app/services/order_service.py` — business logic and transition rules
- `app/routers/orders.py` — order APIs
- `app/jobs/scheduler.py` — background promotion job
- `tests/` — async pytest coverage

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Server runs at `http://127.0.0.1:8000`.

## Common Endpoints

- `GET /health`
- `POST /orders/`
- `GET /orders/{order_id}`
- `GET /orders/`
- `PATCH /orders/{order_id}/status`
- `POST /orders/{order_id}/cancel`

## Configuration

- `DATABASE_URL` defaults to `sqlite+aiosqlite:///./orders.db`
- `SCHEDULER_INTERVAL_MINUTES` defaults to `5`

## Notes

- The scheduler is responsible for moving orders from `PENDING` to `PROCESSING`.
- Manual API status updates are valid only when allowed by the state machine.
- Use the built-in docs at `/docs` or `/redoc` once the server is running.
