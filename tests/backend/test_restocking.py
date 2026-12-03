"""
Tests for restocking API endpoints.
"""
import pytest


@pytest.fixture(autouse=True)
def clean_submitted_orders():
    """Submitted orders live in module-level memory; reset so tests stay independent."""
    import main
    main.submitted_orders.clear()
    yield
    main.submitted_orders.clear()


class TestRestockingRecommendations:
    """Test suite for the recommendations endpoint."""

    def test_recommendations_structure(self, client):
        """Test response shape and per-item fields."""
        response = client.get("/api/restocking/recommendations?budget=100000")
        assert response.status_code == 200

        data = response.json()
        for key in ("budget", "total_cost", "remaining", "full_restock_cost", "items"):
            assert key in data
        assert len(data["items"]) > 0

        for item in data["items"]:
            for key in ("sku", "name", "trend", "forecasted_demand", "on_hand",
                        "quantity", "unit_cost", "line_cost", "lead_time_days"):
                assert key in item
            assert item["quantity"] > 0
            assert item["lead_time_days"] > 0

    def test_total_never_exceeds_budget(self, client):
        """Test the plan stays within budget across a range of budgets."""
        for budget in (0, 50, 500, 5000, 20000, 1000000):
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert data["remaining"] == pytest.approx(budget - data["total_cost"], abs=0.01)
            line_sum = sum(i["line_cost"] for i in data["items"])
            assert data["total_cost"] == pytest.approx(line_sum, abs=0.01)

    def test_zero_budget_returns_no_items(self, client):
        """Test a zero budget funds nothing."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_large_budget_covers_full_need(self, client):
        """Test a huge budget funds every item's full need at the full restock cost."""
        data = client.get("/api/restocking/recommendations?budget=100000000").json()
        assert all(i["quantity"] == i["need"] for i in data["items"])
        assert data["total_cost"] == pytest.approx(data["full_restock_cost"], abs=0.01)

    def test_growing_demand_is_prioritised(self, client):
        """Test increasing-trend items are funded before stable/decreasing ones."""
        data = client.get("/api/restocking/recommendations?budget=100000000").json()
        trends = [i["trend"] for i in data["items"]]
        first_non_increasing = next((n for n, t in enumerate(trends) if t != "increasing"), len(trends))
        assert all(t != "increasing" for t in trends[first_non_increasing:])

    def test_negative_budget_rejected(self, client):
        """Test a negative budget returns 400."""
        response = client.get("/api/restocking/recommendations?budget=-1")
        assert response.status_code == 400

    def test_missing_budget_rejected(self, client):
        """Test budget is required."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422


class TestRestockingOrders:
    """Test suite for submitting and listing restocking orders."""

    def _first_item(self, client):
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        return data["items"][0]

    def test_place_order_and_list(self, client):
        """Test a valid order is created with lead time and appears in the list."""
        item = self._first_item(client)
        payload = {"items": [{"sku": item["sku"], "quantity": 2}], "budget": 100000}

        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 200
        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        assert order["total_value"] == pytest.approx(2 * item["unit_cost"], abs=0.01)
        assert order["lead_time_days"] == item["lead_time_days"]
        assert order["expected_delivery"] > order["order_date"]

        listed = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in listed] == [order["id"]]

    def test_lead_time_is_slowest_item(self, client):
        """Test order lead time is the max across its items."""
        items = client.get("/api/restocking/recommendations?budget=100000000").json()["items"]
        assert len(items) >= 2
        payload = {"items": [{"sku": i["sku"], "quantity": 1} for i in items], "budget": 100000000}
        order = client.post("/api/restocking/orders", json=payload).json()
        assert order["lead_time_days"] == max(i["lead_time_days"] for i in items)

    def test_orders_listed_newest_first(self, client):
        """Test the list is ordered newest first."""
        item = self._first_item(client)
        payload = {"items": [{"sku": item["sku"], "quantity": 1}], "budget": 100000}
        first = client.post("/api/restocking/orders", json=payload).json()
        second = client.post("/api/restocking/orders", json=payload).json()
        listed = client.get("/api/restocking/orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]

    def test_unknown_sku_rejected(self, client):
        """Test an unknown SKU returns 400."""
        payload = {"items": [{"sku": "NOPE-000", "quantity": 1}], "budget": 100000}
        assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_non_positive_quantity_rejected(self, client):
        """Test zero or negative quantities return 400."""
        item = self._first_item(client)
        for qty in (0, -3):
            payload = {"items": [{"sku": item["sku"], "quantity": qty}], "budget": 100000}
            assert client.post("/api/restocking/orders", json=payload).status_code == 400

    def test_over_budget_rejected(self, client):
        """Test the server recomputes the total and rejects orders above budget."""
        item = self._first_item(client)
        payload = {"items": [{"sku": item["sku"], "quantity": 1000}], "budget": 1}
        response = client.post("/api/restocking/orders", json=payload)
        assert response.status_code == 400
        assert client.get("/api/restocking/orders").json() == []

    def test_empty_order_rejected(self, client):
        """Test an order with no items returns 400."""
        response = client.post("/api/restocking/orders", json={"items": [], "budget": 100})
        assert response.status_code == 400

    def test_existing_orders_unaffected(self, client):
        """Test submitting a restock order does not change /api/orders."""
        before = len(client.get("/api/orders").json())
        item = self._first_item(client)
        client.post("/api/restocking/orders",
                    json={"items": [{"sku": item["sku"], "quantity": 1}], "budget": 100000})
        assert len(client.get("/api/orders").json()) == before
