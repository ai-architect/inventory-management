"""
Tests for purchase order endpoints used by the dashboard's shortage "Create PO" flow.
"""
from datetime import date, timedelta

import pytest


@pytest.fixture
def po_payload():
    """Valid create-PO payload for backlog item 1."""
    return {
        "backlog_item_id": "1",
        "supplier_name": "Acme Filters",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": (date.today() + timedelta(days=7)).isoformat(),
        "notes": "Rush order",
    }


class TestPurchaseOrderEndpoints:
    """Test suite for /api/purchase-orders."""

    def test_get_purchase_orders_initially_empty(self, client):
        """No orders exist before any are created."""
        response = client.get("/api/purchase-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_purchase_order(self, client, po_payload):
        """Creating a PO returns 201 with server-set fields."""
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["source"] == "backlog"
        assert po["backlog_item_id"] == "1"
        assert po["supplier_name"] == "Acme Filters"
        assert po["status"] == "pending"
        assert po["lead_time_days"] == 7
        assert po["created_date"] == date.today().isoformat()
        assert len(po["items"]) == 1

        line = po["items"][0]
        assert line["item_sku"] == "FLT-405"
        assert line["quantity"] == 350
        assert abs(po["total_cost"] - 350 * 12.5) < 0.01

    def test_backlog_reports_purchase_order(self, client, po_payload):
        """After creating a PO, the backlog item shows has_purchase_order."""
        client.post("/api/purchase-orders", json=po_payload)
        backlog = {b["id"]: b for b in client.get("/api/backlog").json()}
        assert backlog["1"]["has_purchase_order"] is True
        assert backlog["2"]["has_purchase_order"] is False

    def test_get_purchase_order_by_backlog_item(self, client, po_payload):
        """The PO can be fetched by its backlog item id."""
        created = client.post("/api/purchase-orders", json=po_payload).json()
        response = client.get("/api/purchase-orders/1")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_nonexistent_purchase_order(self, client):
        """Backlog items without a PO return 404."""
        response = client.get("/api/purchase-orders/2")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_purchase_order_unknown_backlog_item(self, client, po_payload):
        """Unknown backlog items return 404."""
        po_payload["backlog_item_id"] = "nonexistent-999"
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 404

    def test_create_duplicate_purchase_order(self, client, po_payload):
        """A backlog item can only have one PO."""
        assert client.post("/api/purchase-orders", json=po_payload).status_code == 201
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 409

    @pytest.mark.parametrize("field,value", [
        ("quantity", 0),
        ("quantity", -5),
        ("unit_cost", 0),
        ("supplier_name", "   "),
        ("expected_delivery_date", "not-a-date"),
    ])
    def test_create_purchase_order_invalid_values(self, client, po_payload, field, value):
        """Invalid field values are rejected with 422."""
        po_payload[field] = value
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 422

    @pytest.mark.parametrize("days", [0, -3])
    def test_create_purchase_order_delivery_not_in_future(self, client, po_payload, days):
        """Delivery dates today or in the past are rejected."""
        po_payload["expected_delivery_date"] = (date.today() + timedelta(days=days)).isoformat()
        response = client.post("/api/purchase-orders", json=po_payload)
        assert response.status_code == 422
