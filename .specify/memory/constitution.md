# Order Processing System Constitution

## Core Principles

### I. Async-First (Non-Negotiable)
All code MUST be fully asynchronous with no blocking I/O. This is a fundamental architectural constraint:
- Use `async`/`await` throughout FastAPI handlers, services, and database operations
- Leverage aiosqlite for non-blocking SQLite access via SQLAlchemy async mode
- APScheduler background jobs MUST be async-aware
- No synchronous database calls, file I/O, or network requests allowed in request paths
- Test infrastructure (fixtures, helpers) MUST support async execution

**Rationale**: Async-first enables efficient concurrent request handling, critical for a high-throughput e-commerce API. Mixing sync code breaks the async contract and creates bottlenecks.

### II. State Machine Integrity
Order status transitions follow a strict, immutable state machine. No deviations are permitted:
- Valid terminal transitions: PENDING → PROCESSING → SHIPPED → DELIVERED
- CANCELLED branch: PENDING → CANCELLED only (no other source)
- DELIVERED and CANCELLED are terminal states with zero outbound transitions
- State enforcement MUST be in the service layer, not reliant on endpoint logic
- All state transitions MUST be idempotent where applicable (e.g., re-promoting a PROCESSING order is a no-op)

**Rationale**: E-commerce orders require strict lifecycle guarantees for compliance, auditability, and customer trust. State machine violations leak into billing, shipping, and refund systems.

### III. Scheduler-Driven Transitions (Non-Negotiable)
The promotion PENDING → PROCESSING transition MUST be triggered exclusively by APScheduler, never via API:
- No HTTP endpoint may directly transition orders to PROCESSING
- APScheduler job runs at a defined frequency (configurable, e.g., every 10 seconds)
- Scheduler MUST batch-promote all eligible PENDING orders atomically
- API endpoints CAN trigger SHIPPED and DELIVERED transitions, but only from correct prior states
- Scheduler job MUST handle concurrent requests gracefully (locking or optimistic concurrency)

**Rationale**: Decoupling API from automated promotion prevents race conditions, allows centralized batch logic, and enables fair scheduling (e.g., FIFO order processing).

### IV. Semantic HTTP Status Codes
All endpoints MUST return semantically correct HTTP status codes. No exceptions:
- `201 Created` for successful POST (order creation)
- `200 OK` for successful GET/PUT (order retrieval, state transitions)
- `400 Bad Request` for malformed input (e.g., invalid order data, invalid state transition)
- `404 Not Found` for missing orders
- `422 Unprocessable Entity` for semantic validation failures (e.g., invalid state transition attempt)
- All error responses MUST include a JSON error body with `detail` field

**Rationale**: Correct status codes enable clients to implement robust retry logic, caching, and error handling. Semantic clarity is non-negotiable for API contracts.

### V. Data Integrity
Database models enforce strict integrity constraints:
- Order primary key: UUID4 (universally unique, no collision risk)
- Order items: Cascade delete on parent order deletion (referential integrity)
- All timestamps: ISO 8601 format (created_at, updated_at, transitioned_at)
- Order items MUST have a non-zero quantity and price
- No partial order updates allowed (all fields MUST be provided in PUT requests, or use PATCH with explicit field validation)

**Rationale**: UUID4 avoids ID guessing attacks. Cascade deletes prevent orphaned records. Strict validation eliminates data corruption bugs.

### VI. Layered Architecture Separation
Strict separation of concerns across three layers:

**Routers** (HTTP handling):
- Only HTTP request/response parsing and status code mapping
- Input validation via Pydantic schemas
- Delegate all business logic to services
- No direct database access

**Services** (business logic):
- State machine enforcement
- Order status transitions
- Business rule validation
- Delegate database CRUD to models (or use SQLAlchemy directly)
- No HTTP knowledge or status codes

**Models** (data layer):
- SQLAlchemy ORM definitions
- Database constraints and relationships
- Query helpers (findById, findByStatus, etc.)
- No business logic

**Rationale**: Clear separation enables independent testing, maintainability, and code reuse. Changes to business logic don't leak into HTTP handling.

### VII. Testing Discipline (Non-Negotiable)
All changes MUST have corresponding tests. Focus areas:
- **State Machine Tests**: Every valid and invalid transition MUST be tested
- **Scheduler Tests**: Batch promotion, idempotency, edge cases (empty queue, large batches)
- **API Tests**: All endpoints, all status codes, all error paths
- **Integration Tests**: End-to-end order lifecycle (create → promote → ship → deliver)
- **Concurrency Tests**: Concurrent state transitions, race condition prevention

**Rationale**: E-commerce systems are mission-critical. State machine violations or scheduler bugs directly impact revenue and customer trust. Comprehensive testing is non-negotiable.

## Technology Stack (Locked)

The following stack is foundational and changes require constitution amendment:
- **Framework**: FastAPI 0.115.0+ (ASGI)
- **ASGI Server**: Uvicorn 0.30.0+ (async HTTP server)
- **ORM**: SQLAlchemy 2.0.35+ (async mode only)
- **Database**: SQLite via aiosqlite 0.20.0+ (no blocking drivers)
- **Background Jobs**: APScheduler 3.10.4+ (async-aware scheduler)
- **Python**: 3.12+ (modern async features, type hints)
- **Testing**: pytest 8.3.3+, pytest-asyncio 0.24+ (async test runner)

Rationale: These technologies provide async-native support, which is fundamental to the Async-First principle. Deviations must be formally justified.

## Development Workflow & Code Review

- **Code Review Gate**: All PRs MUST verify compliance with state machine, async-first, and architectural separation
- **Complexity Justification**: Any new state, transition, or scheduler logic MUST include a comment explaining the business requirement
- **Test Gate**: PRs adding new order states or transitions MUST include tests demonstrating the state machine behavior
- **Scheduler Changes**: APScheduler job modifications MUST be tested for idempotency and batch behavior
- **Documentation**: State machine diagram MUST be maintained in docs/ (e.g., state-machine.md)

## Governance

**Compliance**: This constitution supersedes all other guidance. All PRs, designs, and architectural decisions MUST be evaluated against these principles. Violations MUST be addressed before merge.

**Amendment Process**: Constitution amendments require:
1. Documented justification (business case or technical debt)
2. Impact assessment (which code changes, which tests)
3. Version bump (MAJOR for principle removal, MINOR for new principle or expansion, PATCH for clarification)
4. Migration plan if existing code violates the new principle

**Version Management**: Follow semantic versioning.
- **MAJOR**: Principle removal (backward-incompatible governance change)
- **MINOR**: New principle or significant expansion of existing principle
- **PATCH**: Clarifications, typos, non-semantic refinements

**Version**: 1.0.0 | **Ratified**: 2026-05-15 | **Last Amended**: 2026-05-15
