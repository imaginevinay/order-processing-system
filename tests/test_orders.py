SAMPLE_ORDER = {
    "customer_name": "Alice",
    "items": [
        {"product_name": "Widget", "quantity": 2, "unit_price": 9.99},
        {"product_name": "Gadget", "quantity": 1, "unit_price": 24.50},
    ],
}


# ---------- Create Order ----------


async def test_create_order(client):
    resp = await client.post("/orders/", json=SAMPLE_ORDER)
    assert resp.status_code == 201
    data = resp.json()
    assert data["customer_name"] == "Alice"
    assert data["status"] == "PENDING"
    assert data["total_amount"] == round(2 * 9.99 + 24.50, 2)
    assert len(data["items"]) == 2


async def test_create_order_empty_items(client):
    resp = await client.post(
        "/orders/", json={"customer_name": "Bob", "items": []}
    )
    assert resp.status_code == 422


async def test_create_order_missing_name(client):
    resp = await client.post(
        "/orders/", json={"items": [{"product_name": "X", "quantity": 1, "unit_price": 1.0}]}
    )
    assert resp.status_code == 422


# ---------- Get Order ----------


async def test_get_order(client):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    resp = await client.get(f"/orders/{order_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == order_id


async def test_get_order_not_found(client):
    resp = await client.get("/orders/nonexistent-id")
    assert resp.status_code == 404


# ---------- List Orders ----------


async def test_list_orders(client):
    await client.post("/orders/", json=SAMPLE_ORDER)
    await client.post(
        "/orders/",
        json={"customer_name": "Bob", "items": [{"product_name": "X", "quantity": 1, "unit_price": 5.0}]},
    )

    resp = await client.get("/orders/")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


async def test_list_orders_filter_by_status(client):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    # Cancel one order so it becomes CANCELLED
    await client.post(f"/orders/{order_id}/cancel")

    resp = await client.get("/orders/?status=CANCELLED")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["status"] == "CANCELLED"


# ---------- Update Order Status ----------


async def test_update_status_processing_to_shipped(client, db_session):
    # Create order then promote it to PROCESSING via the service directly
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    # Simulate scheduler promotion
    from app.services.order_service import promote_pending_orders

    count = await promote_pending_orders(db_session)
    assert count == 1

    resp = await client.patch(
        f"/orders/{order_id}/status", json={"status": "SHIPPED"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "SHIPPED"


async def test_update_status_shipped_to_delivered(client, db_session):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    from app.services.order_service import promote_pending_orders

    await promote_pending_orders(db_session)

    await client.patch(f"/orders/{order_id}/status", json={"status": "SHIPPED"})

    resp = await client.patch(
        f"/orders/{order_id}/status", json={"status": "DELIVERED"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "DELIVERED"


async def test_update_status_invalid_transition(client):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    # PENDING → SHIPPED is not allowed (must go through PROCESSING first)
    resp = await client.patch(
        f"/orders/{order_id}/status", json={"status": "SHIPPED"}
    )
    assert resp.status_code == 400


async def test_update_status_pending_to_processing_blocked(client):
    """PENDING → PROCESSING via API is blocked — only scheduler can do this."""
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/orders/{order_id}/status", json={"status": "PROCESSING"}
    )
    assert resp.status_code == 400


# ---------- Cancel Order ----------


async def test_cancel_pending_order(client):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    resp = await client.post(f"/orders/{order_id}/cancel")
    assert resp.status_code == 200
    assert resp.json()["status"] == "CANCELLED"


async def test_cancel_non_pending_order(client, db_session):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    # Promote to PROCESSING
    from app.services.order_service import promote_pending_orders

    await promote_pending_orders(db_session)

    resp = await client.post(f"/orders/{order_id}/cancel")
    assert resp.status_code == 400


async def test_cancel_already_cancelled_order(client):
    create_resp = await client.post("/orders/", json=SAMPLE_ORDER)
    order_id = create_resp.json()["id"]

    await client.post(f"/orders/{order_id}/cancel")

    resp = await client.post(f"/orders/{order_id}/cancel")
    assert resp.status_code == 400