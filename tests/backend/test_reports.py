"""
Tests for reports API endpoints (/api/reports/quarterly and /api/reports/monthly-trends).
"""
import pytest


def _orders(client, query=""):
    """Orders as seen through the same filters, used as the source of truth."""
    return client.get(f"/api/orders{query}").json()


class TestReportsEndpoints:
    """Test suite for the reports endpoints."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        first = data[0]
        for field in ["quarter", "total_orders", "total_revenue", "avg_order_value", "fulfillment_rate"]:
            assert field in first

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        first = data[0]
        for field in ["month", "order_count", "revenue", "delivered_count"]:
            assert field in first

    def test_monthly_trends_sorted_by_month(self, client):
        """Test that monthly trends are in chronological order."""
        months = [m["month"] for m in client.get("/api/reports/monthly-trends").json()]
        assert months == sorted(months)

    def test_quarterly_fulfillment_rate_range(self, client):
        """Test that fulfillment rates are valid percentages."""
        for quarter in client.get("/api/reports/quarterly").json():
            assert 0 <= quarter["fulfillment_rate"] <= 100

    def test_monthly_trends_match_unfiltered_orders(self, client):
        """Test that monthly totals add up to the raw orders."""
        trends = client.get("/api/reports/monthly-trends").json()
        orders = _orders(client)

        assert sum(m["order_count"] for m in trends) == len(orders)
        assert abs(sum(m["revenue"] for m in trends) - sum(o["total_value"] for o in orders)) < 0.01


class TestReportsFilters:
    """The reports must respond to the same global filters as /api/orders."""

    @pytest.mark.parametrize("query", [
        "warehouse=Tokyo",
        "category=Sensors",
        "status=Delivered",
        "month=2025-01",
        "month=Q1-2025",
        "warehouse=San Francisco&category=Power Supplies&status=Delivered",
    ])
    def test_monthly_trends_match_filtered_orders(self, client, query):
        """Test that filtered monthly trends equal the filtered orders."""
        trends = client.get(f"/api/reports/monthly-trends?{query}").json()
        orders = _orders(client, f"?{query}")

        assert sum(m["order_count"] for m in trends) == len(orders)
        assert abs(sum(m["revenue"] for m in trends) - sum(o["total_value"] for o in orders)) < 0.01

    @pytest.mark.parametrize("query", ["warehouse=Tokyo", "category=Sensors", "month=Q1-2025"])
    def test_quarterly_totals_match_filtered_orders(self, client, query):
        """Test that filtered quarterly totals equal the filtered orders."""
        quarters = client.get(f"/api/reports/quarterly?{query}").json()
        orders = _orders(client, f"?{query}")

        # Quarterly rows only cover 2025 orders, so compare against the same subset.
        in_2025 = [o for o in orders if o["order_date"].startswith("2025-")]
        assert sum(q["total_orders"] for q in quarters) == len(in_2025)

    def test_warehouse_filter_reduces_results(self, client):
        """Test that a warehouse filter returns fewer orders than no filter."""
        everything = sum(m["order_count"] for m in client.get("/api/reports/monthly-trends").json())
        one_site = sum(m["order_count"] for m in client.get("/api/reports/monthly-trends?warehouse=Tokyo").json())
        assert 0 < one_site < everything

    def test_single_month_filter_returns_one_month(self, client):
        """Test that a direct month filter returns only that month."""
        data = client.get("/api/reports/monthly-trends?month=2025-01").json()
        assert all(m["month"] == "2025-01" for m in data)

    def test_quarter_filter_returns_only_that_quarter(self, client):
        """Test that a quarter filter returns only that quarter's row."""
        data = client.get("/api/reports/quarterly?month=Q1-2025").json()
        assert [q["quarter"] for q in data] == ["Q1-2025"]

    def test_all_values_behave_like_no_filter(self, client):
        """Test that 'all' on every filter equals the unfiltered response."""
        plain = client.get("/api/reports/monthly-trends").json()
        with_all = client.get(
            "/api/reports/monthly-trends?warehouse=all&category=all&status=all&month=all"
        ).json()
        assert plain == with_all

    def test_filters_matching_nothing_return_empty_list(self, client):
        """Test that filters with no matching orders return an empty list, not an error."""
        for path in ["/api/reports/quarterly", "/api/reports/monthly-trends"]:
            response = client.get(f"{path}?warehouse=Nowhere")
            assert response.status_code == 200
            assert response.json() == []
