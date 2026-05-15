# Feature Specification: Order Processing API

**Feature Branch**: `001-order-processing-api`

**Created**: 2026-05-15

**Status**: Draft

**Input**: User description: "API Specification: 1. GET /health — returns {"status": "ok"} 2. POST /orders/ — creates an order with customer_name (1-255 chars) and items array (min 1 item, each with product_name, quantity ≥ 1, unit_price ≥ 0). Auto-calculates total_amount. Returns 201 with full order. Returns 422 on validation failure. 3. GET /orders/{order_id} — returns single order or 404. 4. GET /orders/?status=X — lists all orders sorted by created_at desc, optional status filter enum. 5. PATCH /orders/{order_id}/status — updates status with body {"status": "NEW_STATUS"}. Enforces state machine: only PROCESSING→SHIPPED and SHIPPED→DELIVERED allowed. Returns 400 for invalid transitions. 6. POST /orders/{order_id}/cancel — cancels order only if PENDING, else 400. Database: Two tables — orders (id UUID PK, customer_name, status enum, total_amount float, created_at, updated_at with auto-timestamps) and order_items (id autoincrement, order_id FK cascade delete, product_name, quantity, unit_price). Relationship is one-to-many eager-loaded. Background Job: APScheduler runs every 5 minutes (configurable via SCHEDULER_INTERVAL_MINUTES env var), selects all PENDING orders and promotes them to PROCESSING. Starts on app startup, stops on shutdown via FastAPI lifespan."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create Order (Priority: P1)

As a customer, I want to create a new order with my name and a list of items so that I can initiate the purchase process.

**Why this priority**: This is the core entry point for the e-commerce system, enabling customers to start transactions.

**Independent Test**: Can be fully tested by sending a POST request to /orders/ with valid customer_name and items array, verifying 201 response with calculated total_amount.

**Acceptance Scenarios**:

1. **Given** valid customer_name and at least one item with product_name, quantity ≥ 1, unit_price ≥ 0, **When** POST to /orders/, **Then** returns 201 with full order including auto-calculated total_amount and UUID id.
2. **Given** invalid input (empty customer_name, no items, quantity < 1, unit_price < 0), **When** POST to /orders/, **Then** returns 422 with validation errors.

---

### User Story 2 - View Single Order (Priority: P2)

As a customer or admin, I want to retrieve details of a specific order so that I can check its status and contents.

**Why this priority**: Essential for order tracking and customer service.

**Independent Test**: Can be fully tested by creating an order, then GET /orders/{id}, verifying 200 response with order details including eager-loaded items.

**Acceptance Scenarios**:

1. **Given** existing order id, **When** GET /orders/{order_id}, **Then** returns 200 with full order data including items.
2. **Given** non-existent order id, **When** GET /orders/{order_id}, **Then** returns 404.

---

### User Story 3 - List Orders (Priority: P3)

As an admin, I want to list all orders optionally filtered by status so that I can monitor order processing.

**Why this priority**: Enables operational visibility into order queue and processing status.

**Independent Test**: Can be fully tested by creating multiple orders with different statuses, then GET /orders/ with/without status filter, verifying sorted list by created_at desc.

**Acceptance Scenarios**:

1. **Given** multiple orders exist, **When** GET /orders/, **Then** returns 200 with all orders sorted by created_at descending.
2. **Given** orders with different statuses, **When** GET /orders/?status=PENDING, **Then** returns 200 with only PENDING orders.

---

### User Story 4 - Update Order Status (Priority: P4)

As a fulfillment system, I want to update order status through allowed transitions so that I can advance orders through the lifecycle.

**Why this priority**: Critical for order fulfillment workflow, ensuring only valid state changes occur.

**Independent Test**: Can be fully tested by creating a PROCESSING order, PATCH /orders/{id}/status to SHIPPED, verifying 200 and status change.

**Acceptance Scenarios**:

1. **Given** order in PROCESSING status, **When** PATCH /orders/{order_id}/status with {"status": "SHIPPED"}, **Then** returns 200 with updated order.
2. **Given** order in SHIPPED status, **When** PATCH /orders/{order_id}/status with {"status": "DELIVERED"}, **Then** returns 200 with updated order.
3. **Given** order in PENDING status, **When** PATCH /orders/{order_id}/status with {"status": "SHIPPED"}, **Then** returns 400 with error message.

---

### User Story 5 - Cancel Order (Priority: P5)

As a customer, I want to cancel my order if it's still pending so that I can stop the transaction before processing begins.

**Why this priority**: Provides customer control over pending orders, important for user experience.

**Independent Test**: Can be fully tested by creating a PENDING order, POST /orders/{id}/cancel, verifying 200 and status changed to CANCELLED.

**Acceptance Scenarios**:

1. **Given** order in PENDING status, **When** POST /orders/{order_id}/cancel, **Then** returns 200 with order status set to CANCELLED.
2. **Given** order in PROCESSING status, **When** POST /orders/{order_id}/cancel, **Then** returns 400 with error message.

---

### User Story 6 - Health Check (Priority: P6)

As a monitoring system, I want to check if the API is healthy so that I can detect service availability.

**Why this priority**: Enables infrastructure monitoring and alerting.

**Independent Test**: Can be fully tested by GET /health, verifying 200 response with {"status": "ok"}.

**Acceptance Scenarios**:

1. **Given** API is running, **When** GET /health, **Then** returns 200 with {"status": "ok"}.

### Edge Cases

- What happens when POST /orders/ with customer_name longer than 255 characters? Returns 422.
- How does system handle PATCH /orders/{id}/status with invalid status value? Returns 400.
- What if background job tries to promote an order that's already PROCESSING? Idempotent, no change.
- How does system handle concurrent requests to update the same order status? Uses database transactions for consistency.
- What if SCHEDULER_INTERVAL_MINUTES is set to invalid value? Defaults to 5 minutes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide GET /health endpoint returning {"status": "ok"} with 200 status.
- **FR-002**: System MUST allow POST /orders/ to create orders with customer_name (1-255 chars) and items array (min 1 item, each with product_name string, quantity integer ≥ 1, unit_price float ≥ 0), auto-calculating total_amount as sum of quantity * unit_price for all items.
- **FR-003**: System MUST return 201 on successful order creation with full order data including UUID id, or 422 on validation failure.
- **FR-004**: System MUST provide GET /orders/{order_id} returning full order with eager-loaded items or 404 if not found.
- **FR-005**: System MUST provide GET /orders/ listing all orders sorted by created_at descending, with optional status filter (PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED).
- **FR-006**: System MUST allow PATCH /orders/{order_id}/status with body {"status": "NEW_STATUS"}, enforcing state machine: only PROCESSING→SHIPPED and SHIPPED→DELIVERED allowed, returning 400 for invalid transitions.
- **FR-007**: System MUST allow POST /orders/{order_id}/cancel only if order is PENDING, setting status to CANCELLED and returning 200, else 400.
- **FR-008**: System MUST use SQLite database with orders table (id UUID PK, customer_name string, status enum, total_amount float, created_at timestamp, updated_at timestamp) and order_items table (id autoincrement PK, order_id UUID FK cascade delete, product_name string, quantity integer, unit_price float).
- **FR-009**: System MUST eager-load order_items relationship in queries.
- **FR-010**: System MUST run APScheduler background job every SCHEDULER_INTERVAL_MINUTES (default 5) to promote all PENDING orders to PROCESSING, starting on app startup and stopping on shutdown via FastAPI lifespan.

### Success Criteria

- **SC-001**: 100% of API endpoints return correct HTTP status codes (201 for creation, 200 for success, 400 for bad requests, 404 for not found, 422 for validation errors).
- **SC-002**: Order creation throughput: 100 orders/second under normal load.
- **SC-003**: State machine integrity: 0 invalid status transitions allowed in production.
- **SC-004**: Background job reliability: 99.9% of PENDING orders promoted within 10 minutes of creation.
- **SC-005**: Data integrity: 100% of orders have valid UUID ids and cascade-deleted items.
- **SC-006**: API availability: 99.5% uptime excluding scheduled maintenance.

### Key Entities

- **Order**: Represents a customer order with id (UUID), customer_name, status (enum: PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED), total_amount (calculated), created_at, updated_at, and one-to-many relationship with OrderItems.
- **OrderItem**: Represents an item in an order with id (autoincrement), order_id (FK), product_name, quantity, unit_price.

### Assumptions

- Status enum values are fixed as PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED.
- SCHEDULER_INTERVAL_MINUTES defaults to 5 if not set.
- Timestamps are auto-managed by database.
- All monetary values use float for simplicity (in production, consider decimal for precision).
- No authentication/authorization required for MVP.
- SQLite is sufficient for development/demo; production may require PostgreSQL.

### Key Entities *(include if feature involves data)*

- **[Entity 1]**: [What it represents, key attributes without implementation]
- **[Entity 2]**: [What it represents, relationships to other entities]

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: [Measurable metric, e.g., "Users can complete account creation in under 2 minutes"]
- **SC-002**: [Measurable metric, e.g., "System handles 1000 concurrent users without degradation"]
- **SC-003**: [User satisfaction metric, e.g., "90% of users successfully complete primary task on first attempt"]
- **SC-004**: [Business metric, e.g., "Reduce support tickets related to [X] by 50%"]

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

- [Assumption about target users, e.g., "Users have stable internet connectivity"]
- [Assumption about scope boundaries, e.g., "Mobile support is out of scope for v1"]
- [Assumption about data/environment, e.g., "Existing authentication system will be reused"]
- [Dependency on existing system/service, e.g., "Requires access to the existing user profile API"]
