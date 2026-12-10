"""
Tests for Restocking API endpoints (recommendations and restock orders).
"""
from datetime import date, timedelta


class TestRestockingEndpoints:
    """Test suite for /api/restocking endpoints."""

    def test_demand_forecast_has_cost_and_lead_time(self, client):
        """Forecast items carry the pricing data Restocking depends on."""
        data = client.get("/api/demand").json()
        for forecast in data:
            assert isinstance(forecast["unit_cost"], (int, float))
            assert forecast["unit_cost"] > 0
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["lead_time_days"] > 0

    def test_get_recommendations_structure(self, client):
        """Test the recommendation response structure."""
        response = client.get("/api/restocking/recommendations?budget=5000")
        assert response.status_code == 200

        data = response.json()
        for field in ("budget", "full_need_cost", "total_cost", "remaining", "items"):
            assert field in data
        assert len(data["items"]) > 0
        for item in data["items"]:
            for field in ("item_sku", "item_name", "trend", "recommended_quantity",
                          "unit_cost", "lead_time_days", "line_total"):
                assert field in item
            assert item["recommended_quantity"] > 0
            assert abs(item["line_total"] - item["recommended_quantity"] * item["unit_cost"]) < 0.01

    def test_recommendations_zero_budget(self, client):
        """A zero budget recommends nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_recommendations_stay_within_budget(self, client):
        """Totals never exceed the budget, and totals/remaining add up."""
        for budget in (50, 1000, 5000, 20000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            line_sum = sum(item["line_total"] for item in data["items"])
            assert data["total_cost"] <= budget
            assert abs(data["total_cost"] - line_sum) < 0.01
            assert abs(data["remaining"] - (budget - data["total_cost"])) < 0.01

    def test_recommendations_never_exceed_forecast_need(self, client):
        """Quantities are capped at forecasted - current demand; items without growth are skipped."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        for item in data["items"]:
            f = forecasts[item["item_sku"]]
            need = f["forecasted_demand"] - f["current_demand"]
            assert need > 0
            assert item["recommended_quantity"] == need
        # With an unlimited budget everything with a need is covered
        assert abs(data["total_cost"] - data["full_need_cost"]) < 0.01

    def test_recommendations_rank_increasing_trend_first(self, client):
        """Increasing-trend items come before stable ones."""
        data = client.get("/api/restocking/recommendations?budget=1000000").json()
        trends = [item["trend"] for item in data["items"]]
        rank = {"increasing": 0, "stable": 1, "decreasing": 2}
        assert trends == sorted(trends, key=rank.get)
        assert trends[0] == "increasing"

    def test_recommendations_partial_fill(self, client):
        """A budget below the top item's full need buys a partial quantity of it."""
        full = client.get("/api/restocking/recommendations?budget=1000000").json()
        top = full["items"][0]
        budget = top["line_total"] / 2

        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        first = data["items"][0]
        assert first["item_sku"] == top["item_sku"]
        assert 0 < first["recommended_quantity"] < top["recommended_quantity"]

    def test_recommendations_negative_budget(self, client):
        """Negative budgets are rejected."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 422

    def test_recommendations_missing_budget(self, client):
        """Budget is required."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422

    def test_place_restock_order(self, client):
        """Placing an order uses server-side prices and the slowest lead time."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        payload = {
            "budget": 10000,
            "items": [
                {"item_sku": "WDG-001", "quantity": 10},
                {"item_sku": "CTL-330", "quantity": 1},
            ],
        }
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 201

        po = response.json()
        assert po["source"] == "restock"
        assert po["backlog_item_id"] is None
        assert po["status"] == "pending"
        assert len(po["items"]) == 2

        expected_total = (10 * forecasts["WDG-001"]["unit_cost"]
                          + 1 * forecasts["CTL-330"]["unit_cost"])
        assert abs(po["total_cost"] - expected_total) < 0.01

        expected_lead = max(forecasts["WDG-001"]["lead_time_days"],
                            forecasts["CTL-330"]["lead_time_days"])
        assert po["lead_time_days"] == expected_lead
        assert po["created_date"] == date.today().isoformat()
        assert po["expected_delivery_date"] == (date.today() + timedelta(days=expected_lead)).isoformat()

    def test_placed_order_listed_in_purchase_orders(self, client):
        """Submitted restock orders appear in the purchase order list, newest first."""
        first = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"item_sku": "GSK-203", "quantity": 5}]}).json()
        second = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"item_sku": "FLT-405", "quantity": 5}]}).json()

        listed = client.get("/api/purchase-orders").json()
        ids = [po["id"] for po in listed]
        assert ids.index(second["id"]) < ids.index(first["id"])

    def test_restock_order_over_budget(self, client):
        """Orders above the budget are rejected."""
        response = client.post("/api/restocking/orders", json={
            "budget": 100, "items": [{"item_sku": "MTR-304", "quantity": 1}]})
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"]

    def test_restock_order_ignores_client_prices(self, client):
        """Extra fields such as unit_cost from the client have no effect."""
        # MTR-304 really costs 865.00, so a 100 budget only "fits" if the client price were used
        response = client.post("/api/restocking/orders", json={
            "budget": 100,
            "items": [{"item_sku": "MTR-304", "quantity": 1, "unit_cost": 0.01}]})
        assert response.status_code == 400

    def test_restock_order_unknown_sku(self, client):
        """Unknown SKUs return 404."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"item_sku": "NOPE-999", "quantity": 1}]})
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_restock_order_empty_items(self, client):
        """An order needs at least one line."""
        response = client.post("/api/restocking/orders", json={"budget": 1000, "items": []})
        assert response.status_code == 422

    def test_restock_order_non_positive_quantity(self, client):
        """Quantities must be positive."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000, "items": [{"item_sku": "WDG-001", "quantity": 0}]})
        assert response.status_code == 422

    def test_restock_order_duplicate_sku(self, client):
        """The same SKU twice in one order is rejected."""
        response = client.post("/api/restocking/orders", json={
            "budget": 1000,
            "items": [{"item_sku": "GSK-203", "quantity": 1}, {"item_sku": "GSK-203", "quantity": 2}]})
        assert response.status_code == 400
