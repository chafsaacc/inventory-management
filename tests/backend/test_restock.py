"""
Tests for the restocking endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Submitted restock orders live in memory, so reset them between tests."""
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


class TestRestockRecommendations:
    def test_default_budget_covers_full_restock(self, client):
        response = client.get("/api/restock/recommendations")
        assert response.status_code == 200
        data = response.json()
        assert data["budget"] == pytest.approx(data["full_restock_cost"])
        assert data["total_cost"] == pytest.approx(data["full_restock_cost"])
        assert all(item["quantity"] == item["shortfall"] for item in data["items"])

    def test_items_with_enough_stock_are_skipped(self, client):
        data = client.get("/api/restock/recommendations").json()
        # PSU-501 has 420 on hand against a forecast of 252
        assert "PSU-501" not in [item["sku"] for item in data["items"]]

    def test_recommendations_stay_within_budget(self, client):
        data = client.get("/api/restock/recommendations?budget=10000").json()
        assert data["total_cost"] <= 10000
        assert data["remaining_budget"] == pytest.approx(10000 - data["total_cost"])

    def test_increasing_demand_comes_first(self, client):
        data = client.get("/api/restock/recommendations?budget=5000").json()
        assert data["items"][0]["trend"] == "increasing"

    def test_zero_budget_returns_no_items(self, client):
        data = client.get("/api/restock/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_negative_budget_is_rejected(self, client):
        response = client.get("/api/restock/recommendations?budget=-1")
        assert response.status_code == 400


class TestRestockOrders:
    def test_place_order(self, client):
        response = client.post("/api/restock/orders", json={"budget": 20000})
        assert response.status_code == 201
        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert order["total_cost"] <= 20000
        assert order["lead_time_days"] == max(item["lead_time_days"] for item in order["items"])

    def test_placed_orders_are_listed_newest_first(self, client):
        client.post("/api/restock/orders", json={"budget": 5000})
        client.post("/api/restock/orders", json={"budget": 8000})
        orders = client.get("/api/restock/orders").json()
        assert [o["budget"] for o in orders] == [8000, 5000]

    def test_budget_too_small_is_rejected(self, client):
        response = client.post("/api/restock/orders", json={"budget": 1})
        assert response.status_code == 400

    def test_missing_budget_is_rejected(self, client):
        response = client.post("/api/restock/orders", json={})
        assert response.status_code == 422
