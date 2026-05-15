# Quickstart: Order Processing API

**Date**: 2026-05-15

## Prerequisites

- Python 3.12+
- pip (Python package manager)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd order-processing-system
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

1. Start the server:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Usage Examples

### Health Check
```bash
curl http://localhost:8000/health
# Response: {"status": "ok"}
```

### Create an Order
```bash
curl -X POST http://localhost:8000/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "John Doe",
    "items": [
      {
        "product_name": "Widget A",
        "quantity": 2,
        "unit_price": 15.99
      },
      {
        "product_name": "Widget B",
        "quantity": 1,
        "unit_price": 25.50
      }
    ]
  }'
# Response: 201 Created with full order data (total_amount = 57.48)
```

### Get an Order
```bash
curl http://localhost:8000/orders/{order-uuid}
# Response: 200 OK with full order data
```

### List Orders
```bash
curl http://localhost:8000/orders/
# Response: 200 OK with array of orders

curl "http://localhost:8000/orders/?status=PENDING"
# Response: 200 OK with filtered orders
```

### Update Order Status
```bash
curl -X PATCH http://localhost:8000/orders/{order-uuid}/status \
  -H "Content-Type: application/json" \
  -d '{"status": "SHIPPED"}'
# Response: 200 OK with updated order
```

### Cancel Order
```bash
curl -X POST http://localhost:8000/orders/{order-uuid}/cancel
# Response: 200 OK with cancelled order
```

## Configuration

Environment variables:
- `DATABASE_URL`: SQLite database path (default: `sqlite+aiosqlite:///./orders.db`)
- `SCHEDULER_INTERVAL_MINUTES`: Background job interval (default: 5)

## Testing

Run tests:
```bash
pytest
```

## Development

- API documentation: `http://localhost:8000/docs` (Swagger UI)
- ReDoc: `http://localhost:8000/redoc`