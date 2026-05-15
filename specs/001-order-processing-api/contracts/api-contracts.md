# API Contracts: Order Processing System

**Date**: 2026-05-15

## Health Check

### GET /health
**Purpose**: Service health verification

**Request**:
- Method: GET
- Path: /health
- Headers: None required
- Body: None

**Response**:
- Status: 200 OK
- Content-Type: application/json
- Body:
```json
{
  "status": "ok"
}
```

**Error Responses**: None defined

## Create Order

### POST /orders/
**Purpose**: Create a new order with items

**Request**:
- Method: POST
- Path: /orders/
- Headers: Content-Type: application/json
- Body:
```json
{
  "customer_name": "string (1-255 chars)",
  "items": [
    {
      "product_name": "string",
      "quantity": "integer ≥1",
      "unit_price": "float ≥0"
    }
  ]
}
```

**Response**:
- Status: 201 Created
- Content-Type: application/json
- Body: Full OrderResponse (see schemas below)

**Error Responses**:
- 422 Unprocessable Entity: Validation errors
```json
{
  "detail": [
    {
      "loc": ["body", "customer_name"],
      "msg": "ensure this value has at least 1 characters",
      "type": "value_error.const"
    }
  ]
}
```

## Get Order

### GET /orders/{order_id}
**Purpose**: Retrieve single order details

**Request**:
- Method: GET
- Path: /orders/{order_id} (UUID4 format)
- Headers: None required
- Body: None

**Response**:
- Status: 200 OK
- Content-Type: application/json
- Body: Full OrderResponse

**Error Responses**:
- 404 Not Found:
```json
{
  "detail": "Order not found"
}
```

## List Orders

### GET /orders/
**Purpose**: List orders with optional status filter

**Request**:
- Method: GET
- Path: /orders/?status={PENDING|PROCESSING|SHIPPED|DELIVERED|CANCELLED}
- Headers: None required
- Body: None

**Response**:
- Status: 200 OK
- Content-Type: application/json
- Body: Array of OrderResponse, sorted by created_at desc

## Update Order Status

### PATCH /orders/{order_id}/status
**Purpose**: Update order status through allowed transitions

**Request**:
- Method: PATCH
- Path: /orders/{order_id}/status
- Headers: Content-Type: application/json
- Body:
```json
{
  "status": "SHIPPED" | "DELIVERED"
}
```

**Response**:
- Status: 200 OK
- Content-Type: application/json
- Body: Updated OrderResponse

**Error Responses**:
- 400 Bad Request: Invalid transition
```json
{
  "detail": "Invalid status transition from PROCESSING to CANCELLED"
}
```
- 404 Not Found: Order not found

## Cancel Order

### POST /orders/{order_id}/cancel
**Purpose**: Cancel order if in PENDING status

**Request**:
- Method: POST
- Path: /orders/{order_id}/cancel
- Headers: None required
- Body: None

**Response**:
- Status: 200 OK
- Content-Type: application/json
- Body: Updated OrderResponse with status CANCELLED

**Error Responses**:
- 400 Bad Request: Order not in PENDING status
```json
{
  "detail": "Order cannot be cancelled"
}
```
- 404 Not Found: Order not found

## Data Schemas

### OrderResponse
```json
{
  "id": "uuid4",
  "customer_name": "string",
  "status": "PENDING|PROCESSING|SHIPPED|DELIVERED|CANCELLED",
  "total_amount": "float",
  "created_at": "ISO 8601 timestamp",
  "updated_at": "ISO 8601 timestamp",
  "items": [
    {
      "id": "integer",
      "product_name": "string",
      "quantity": "integer",
      "unit_price": "float"
    }
  ]
}
```

### OrderItemResponse
```json
{
  "id": "integer",
  "product_name": "string",
  "quantity": "integer",
  "unit_price": "float"
}
```