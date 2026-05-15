# Order Processing System — Full Specification

## 1. Project Overview

An **asynchronous e-commerce Order Processing API** built with FastAPI that manages the complete lifecycle of customer orders — from creation through processing, shipping, delivery, and cancellation — with a background scheduler that automatically promotes pending orders.

---

## 2. Tech Stack

| Layer              | Technology                         |
| ------------------ | ---------------------------------- |
| Framework          | FastAPI 0.115.0                    |
| ASGI Server        | Uvicorn 0.30.0                     |
| ORM                | SQLAlchemy 2.0.35 (async mode)     |
| Database           | SQLite via aiosqlite 0.20.0        |
| Background Jobs    | APScheduler 3.10.4                 |
| Testing            | pytest 8.3.3 + pytest-asyncio 0.24 |
| HTTP Test Client   | httpx 0.27.2                       |
| Python             | 3.12+                              |

---

## 3. Project Structure

```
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

---

## 4. Configuration (`app/config.py`)

| Variable                     | Default                          | Description                              |
| ---------------------------- | -------------------------------- | ---------------------------------------- |
| `DATABASE_URL`               | `sqlite+aiosqlite:///./orders.db`| Async database connection string         |
| `SCHEDULER_INTERVAL_MINUTES` | `5`                              | Minutes between pending-order promotions |

Both are overridable via **environment variables**.

---

## 5. Database Schema

### 5.1 `orders` Table

| Column          | Type              | Constraints                              |
| --------------- | ----------------- | ---------------------------------------- |
| `id`            | String(36)        | PK, UUID auto-generated                  |
| `customer_name` | String(255)       | NOT NULL                                 |
| `status`        | Enum(OrderStatus) | NOT NULL, default `PENDING`, indexed     |
| `total_amount`  | Float             | NOT NULL, default 0.0                    |
| `created_at`    | DateTime(tz)      | NOT NULL, auto UTC now, indexed          |
| `updated_at`    | DateTime(tz)      | NOT NULL, auto UTC now, auto on-update   |

### 5.2 `order_items` Table

| Column         | Type        | Constraints                                        |
| -------------- | ----------- | -------------------------------------------------- |
| `id`           | Integer     | PK, auto-increment                                 |
| `order_id`     | String(36)  | FK → `orders.id`, ON DELETE CASCADE, NOT NULL       |
| `product_name` | String(255) | NOT NULL                                           |
| `quantity`     | Integer     | NOT NULL                                           |
| `unit_price`   | Float       | NOT NULL                                           |

**Relationship:** `Order` ↔ `OrderItem` — one-to-many, cascade delete, eager-loaded (`selectin`).

---

## 6. Order Status State Machine

```
PENDING ──(background scheduler)──► PROCESSING ──(manual PATCH)──► SHIPPED ──(manual PATCH)──► DELIVERED
   │
   └──(POST /cancel)──► CANCELLED
```

### Valid Transitions

| From         | To          | Triggered By                   |
| ------------ | ----------- | ------------------------------ |
| `PENDING`    | `PROCESSING`| Background scheduler only      |
| `PENDING`    | `CANCELLED` | `POST /orders/{id}/cancel`     |
| `PROCESSING` | `SHIPPED`   | `PATCH /orders/{id}/status`    |
| `SHIPPED`    | `DELIVERED` | `PATCH /orders/{id}/status`    |

### Blocked Transitions

- `PENDING → PROCESSING` via API is **blocked** (scheduler-only)
- `PENDING → SHIPPED` or `PENDING → DELIVERED` — **not allowed**
- Cancel from any status other than `PENDING` — **not allowed**
- `DELIVERED` and `CANCELLED` are **terminal states** (no further transitions)

---

## 7. API Endpoints

Base URL: `http://127.0.0.1:8000`

### 7.1 Health Check

| Method | Path      | Description        |
| ------ | --------- | ------------------ |
| GET    | `/health` | Server health ping |

**Response:** `{"status": "ok"}`

---

### 7.2 Create Order

| Method | Path      | Status  |
| ------ | --------- | ------- |
| POST   | `/orders/`| 201     |

**Request Body:**
```json
{
  "customer_name": "John Doe",
  "items": [
    { "product_name": "Laptop", "quantity": 1, "unit_price": 999.99 },
    { "product_name": "Mouse", "quantity": 2, "unit_price": 25.50 }
  ]
}
```

**Validation Rules:**
- `customer_name`: required, 1–255 characters
- `items`: required, at least 1 item
- Each item: `product_name` (1–255 chars), `quantity` (≥ 1), `unit_price` (≥ 0)

**Response:** Full `OrderResponse` with status `PENDING`, auto-calculated `total_amount`.

**Error:** `422 Unprocessable Entity` for validation failures.

---

### 7.3 Get Order by ID

| Method | Path               | Status |
| ------ | ------------------ | ------ |
| GET    | `/orders/{order_id}`| 200   |

**Error:** `404 Not Found` if order does not exist.

---

### 7.4 List Orders

| Method | Path       | Status |
| ------ | ---------- | ------ |
| GET    | `/orders/` | 200    |

**Query Parameters:**
- `status` (optional): Filter by `PENDING`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`

**Response:** Array of `OrderResponse`, sorted by `created_at` descending.

---

### 7.5 Update Order Status

| Method | Path                         | Status |
| ------ | ---------------------------- | ------ |
| PATCH  | `/orders/{order_id}/status`  | 200    |

**Request Body:**
```json
{ "status": "SHIPPED" }
```

**Valid values for status:** `PENDING`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`

**Error:** `400 Bad Request` if the transition is not allowed per the state machine.

---

### 7.6 Cancel Order

| Method | Path                        | Status |
| ------ | --------------------------- | ------ |
| POST   | `/orders/{order_id}/cancel` | 200    |

**Error:** `400 Bad Request` if order is not in `PENDING` status.

---

### Response Schema (`OrderResponse`)

```json
{
  "id": "uuid-string",
  "customer_name": "John Doe",
  "status": "PENDING",
  "total_amount": 1050.99,
  "created_at": "2026-05-15T10:30:00+00:00",
  "updated_at": "2026-05-15T10:30:00+00:00",
  "items": [
    {
      "id": 1,
      "product_name": "Laptop",
      "quantity": 1,
      "unit_price": 999.99
    }
  ]
}
```

---

## 8. Background Scheduler

- **Engine:** APScheduler `BackgroundScheduler`
- **Job:** `promote_pending_orders` — selects all orders with status `PENDING` and updates them to `PROCESSING`
- **Interval:** Every 5 minutes (configurable via `SCHEDULER_INTERVAL_MINUTES` env var)
- **Lifecycle:** Starts on app startup, stops on app shutdown (managed via FastAPI `lifespan`)

---

## 9. How to Run

### 9.1 Setup

```bash
# Create and activate virtual environment
python -m venv venv
# Windows:
.\venv\Scripts\Activate.ps1
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 9.2 Start the Server

```bash
uvicorn app.main:app --reload
```

Server runs at `http://127.0.0.1:8000`.

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

### 9.3 Run Tests

```bash
pytest
```

All 16 tests should pass. Tests use an **in-memory SQLite** database that is created/destroyed per test.

### 9.4 Environment Overrides

```powershell
# Shorten scheduler interval to 1 minute
$env:SCHEDULER_INTERVAL_MINUTES = "1"
uvicorn app.main:app --reload
```

---

## 10. Manual Testing Workflow (Swagger / Postman)

### Step 1 — Health Check
```
GET /health  →  200  {"status": "ok"}
```

### Step 2 — Create Order
```
POST /orders/
Body: { "customer_name": "Alice", "items": [{"product_name": "Widget", "quantity": 2, "unit_price": 9.99}] }
→ 201 — status: PENDING, copy the "id"
```

### Step 3 — Get Order
```
GET /orders/{order_id}  →  200
```

### Step 4 — List All Orders
```
GET /orders/  →  200 (array)
GET /orders/?status=PENDING  →  200 (filtered)
```

### Step 5 — Verify Invalid Transition is Blocked
```
PATCH /orders/{order_id}/status  Body: {"status": "SHIPPED"}
→ 400 (PENDING → SHIPPED not allowed)
```

### Step 6 — Wait for Scheduler (~5 min)
Then confirm status changed:
```
GET /orders/{order_id}  →  status: PROCESSING
```

### Step 7 — PROCESSING → SHIPPED
```
PATCH /orders/{order_id}/status  Body: {"status": "SHIPPED"}  →  200
```

### Step 8 — SHIPPED → DELIVERED
```
PATCH /orders/{order_id}/status  Body: {"status": "DELIVERED"}  →  200
```

### Step 9 — Test Cancel (new order)
```
POST /orders/  →  (create new order, copy id)
POST /orders/{new_id}/cancel  →  200, status: CANCELLED
```

### Step 10 — Test Cancel on Non-Pending (should fail)
```
POST /orders/{delivered_order_id}/cancel  →  400
```

---

## 11. Test Suite Summary

### `test_orders.py` — 14 API Tests

| #  | Test Name                                      | Verifies                                           |
| -- | ---------------------------------------------- | -------------------------------------------------- |
| 1  | `test_create_order`                            | Order creation with correct total, status, items   |
| 2  | `test_create_order_empty_items`                | Rejects empty items list (422)                     |
| 3  | `test_create_order_missing_name`               | Rejects missing customer_name (422)                |
| 4  | `test_get_order`                               | Fetches order by ID                                |
| 5  | `test_get_order_not_found`                     | 404 for nonexistent ID                             |
| 6  | `test_list_orders`                             | Returns all orders                                 |
| 7  | `test_list_orders_filter_by_status`            | Filters by status query param                      |
| 8  | `test_update_status_processing_to_shipped`     | Valid transition PROCESSING → SHIPPED              |
| 9  | `test_update_status_shipped_to_delivered`       | Valid transition SHIPPED → DELIVERED               |
| 10 | `test_update_status_invalid_transition`         | Blocks PENDING → SHIPPED (400)                     |
| 11 | `test_update_status_pending_to_processing_blocked` | Blocks manual PENDING → PROCESSING (400)       |
| 12 | `test_cancel_pending_order`                    | Cancel PENDING order succeeds                      |
| 13 | `test_cancel_non_pending_order`                | Cancel PROCESSING order fails (400)                |
| 14 | `test_cancel_already_cancelled_order`          | Cancel already-cancelled order fails (400)         |

### `test_scheduler.py` — 2 Service-Level Tests

| #  | Test Name                          | Verifies                                                |
| -- | ---------------------------------- | ------------------------------------------------------- |
| 1  | `test_promote_pending_orders`      | Promotes exactly 2 PENDING orders, skips PROCESSING one |
| 2  | `test_promote_no_pending_orders`   | Returns 0 when no PENDING orders exist                  |

---

## 12. Key Design Decisions

1. **Async everything** — SQLAlchemy async engine + aiosqlite for non-blocking DB I/O.
2. **State machine enforcement** — `VALID_TRANSITIONS` dict in `order_service.py` ensures only allowed status changes pass.
3. **Scheduler-only promotion** — `PENDING → PROCESSING` cannot be triggered via the API; it simulates real-world batch processing.
4. **UUID primary keys** — Orders use UUID4 strings for globally unique, non-sequential IDs.
5. **Eager loading** — `OrderItem` uses `selectin` strategy to avoid N+1 queries.
6. **In-memory test DB** — Tests are fast and isolated; no file cleanup needed.
7. **Lifespan context manager** — Tables are created and scheduler is started/stopped cleanly.