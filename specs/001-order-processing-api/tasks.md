# Tasks: Order Processing API

**Input**: Design documents from `/specs/001-order-processing-api/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included as per feature requirements (16 async tests total)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `app/`, `tests/` at repository root

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create app/config.py — DATABASE_URL and SCHEDULER_INTERVAL_MINUTES from os.getenv with defaults
- [X] T002 Create app/database.py — create_async_engine, async_sessionmaker, DeclarativeBase, async get_db generator yielding sessions
- [X] T003 Create app/models.py — OrderStatus str enum (PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED), Order model with UUID default, mapped columns, timestamps, relationship to OrderItem. OrderItem model with FK cascade
- [X] T004 Create app/schemas.py — OrderItemCreate (product_name min 1, quantity ge 1, unit_price ge 0), OrderCreate (customer_name min 1, items min_length 1), OrderStatusUpdate, OrderItemResponse, OrderResponse with datetime and nested items

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST complete before ANY user story can be implemented

- [X] T005 Create app/services/order_service.py — VALID_TRANSITIONS dict, create_order (sum total), get_order (raise 404), list_orders (select with optional where + order_by), update_order_status (check allowed transitions), cancel_order (PENDING check), promote_pending_orders (batch update returning count)
- [X] T006 Create app/jobs/scheduler.py — BackgroundScheduler, async _promote_pending with async_session, sync wrapper using asyncio.run, start_scheduler (add_job interval), stop_scheduler
- [X] T007 Create app/main.py — FastAPI with lifespan (create_all tables, start/stop scheduler), include orders router, GET /health
- [X] T008 Create tests/conftest.py — in-memory sqlite engine, override get_db, autouse setup_db fixture (create_all/drop_all), client fixture (httpx ASGITransport), db_session fixture

## Phase 3: User Story 1 - Create Order (Priority: P1)

**Goal**: Enable customers to create new orders with items
**Independent Test**: Can be fully tested by POST /orders/ with valid data and verifying 201 response with calculated total

- [X] T009 [US1] Add POST / endpoint to app/routers/orders.py for order creation with 201 response
- [X] T010 [US1] Add tests for order creation (happy path and validation failures) to tests/test_orders.py

## Phase 4: User Story 2 - View Single Order (Priority: P2)

**Goal**: Allow customers/admins to retrieve order details
**Independent Test**: Can be fully tested by creating order then GET /orders/{id} and verifying 200 response

- [X] T011 [US2] Add GET /{id} endpoint to app/routers/orders.py for single order retrieval with 404 handling
- [X] T012 [US2] Add tests for order retrieval (found and 404) to tests/test_orders.py

## Phase 5: User Story 3 - List Orders (Priority: P3)

**Goal**: Enable admins to monitor orders with optional status filtering
**Independent Test**: Can be fully tested by creating orders then GET /orders/ with/without status filter

- [X] T013 [US3] Add GET / endpoint to app/routers/orders.py for order listing with optional status filter and sorting
- [X] T014 [US3] Add tests for order listing (all and filtered) to tests/test_orders.py

## Phase 6: User Story 4 - Update Order Status (Priority: P4)

**Goal**: Allow fulfillment systems to advance orders through valid state transitions
**Independent Test**: Can be fully tested by creating PROCESSING order then PATCH /orders/{id}/status to SHIPPED

- [X] T015 [US4] Add PATCH /{id}/status endpoint to app/routers/orders.py for status updates with transition validation
- [X] T016 [US4] Add tests for status updates (valid transitions and blocked) to tests/test_orders.py

## Phase 7: User Story 5 - Cancel Order (Priority: P5)

**Goal**: Enable customers to cancel pending orders
**Independent Test**: Can be fully tested by creating PENDING order then POST /orders/{id}/cancel

- [X] T017 [US5] Add POST /{id}/cancel endpoint to app/routers/orders.py for order cancellation with PENDING check
- [X] T018 [US5] Add tests for order cancellation (success and failures) to tests/test_orders.py

## Phase 8: User Story 6 - Health Check (Priority: P6)

**Goal**: Provide service health monitoring
**Independent Test**: Can be fully tested by GET /health and verifying {"status": "ok"}

- [X] T019 [US6] Ensure GET /health endpoint is implemented in app/main.py
- [X] T020 [US6] Add test for health check endpoint to tests/test_orders.py

## Phase 9: Scheduler Testing

**Purpose**: Validate background job functionality

- [X] T021 Add tests for scheduler (promote_pending_orders with mixed statuses, no pending orders) to tests/test_scheduler.py

## Dependencies

**User Story Completion Order**:
1. US1 (Create Order) - Foundation for all other stories
2. US2 (View Order) - Requires order creation
3. US3 (List Orders) - Requires order creation
4. US4 (Update Status) - Requires order creation and viewing
5. US5 (Cancel Order) - Requires order creation
6. US6 (Health Check) - Independent infrastructure

**Parallel Execution Examples**:
- After US1: Implement US2 and US3 in parallel (different endpoints, shared models)
- After US2/US3: Implement US4 and US5 in parallel (different endpoints, shared service logic)
- US6 can be implemented anytime after foundational setup

## Implementation Strategy

**MVP Scope**: User Story 1 (Create Order) + Foundational infrastructure
**Incremental Delivery**: Each user story delivers independent value
**Testing Approach**: Async pytest with in-memory SQLite, httpx client
**Validation**: All tasks follow constitution principles (async-first, state machine integrity, etc.)