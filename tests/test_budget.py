"""Automated tests for budget-pocket-api."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import BudgetDB, create_app


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db = BudgetDB(tmp_path / "budget.db")
    app = create_app(db=db)
    return TestClient(app)


def test_serves_ui_and_seeded_transactions(client: TestClient):
    home = client.get("/")
    assert home.status_code == 200
    assert "Budget Pocket" in home.text
    assert "₹" in home.text

    js = client.get("/static/app.js")
    assert js.status_code == 200
    assert "₹" in js.text

    txs = client.get("/api/transactions")
    assert txs.status_code == 200
    assert txs.json()["count"] >= 3


def test_summary_aggregates_income_and_expenses(client: TestClient):
    summary = client.get("/api/summary")
    assert summary.status_code == 200
    data = summary.json()
    assert data["total_income"] > 0
    assert data["total_expenses"] > 0
    assert data["net_balance"] == round(data["total_income"] - data["total_expenses"], 2)
    assert len(data["expense_by_category"]) >= 1


def test_create_update_filter_and_delete_transaction(client: TestClient):
    # Invalid negative amount rejected
    bad = client.post(
        "/api/transactions",
        json={
            "tx_type": "expense",
            "category": "Food",
            "amount": -10,
            "note": "Invalid",
            "tx_date": "2026-03-10",
        },
    )
    assert bad.status_code == 422

    # Invalid date format rejected
    bad_date = client.post(
        "/api/transactions",
        json={
            "tx_type": "expense",
            "category": "Food",
            "amount": 15.5,
            "note": "Bad date",
            "tx_date": "10/03/2026",
        },
    )
    assert bad_date.status_code == 422

    # Create valid transaction
    created = client.post(
        "/api/transactions",
        json={
            "tx_type": "expense",
            "category": "Books",
            "amount": 24.5,
            "note": "Python Crash Course",
            "tx_date": "2026-03-15",
        },
    )
    assert created.status_code == 201
    tx = created.json()
    tx_id = tx["id"]
    assert tx["amount"] == 24.5

    # Update transaction via PUT
    updated = client.put(
        f"/api/transactions/{tx_id}",
        json={
            "tx_type": "expense",
            "category": "Learning",
            "amount": 29.0,
            "note": "Updated book price",
            "tx_date": "2026-03-15",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["category"] == "Learning"
    assert updated.json()["amount"] == 29.0

    # Filter by month and category
    filtered = client.get("/api/transactions?month=2026-03&category=Learning")
    assert filtered.status_code == 200
    assert any(item["id"] == tx_id for item in filtered.json()["transactions"])

    # Delete transaction
    deleted = client.delete(f"/api/transactions/{tx_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    # Missing returns 404
    missing = client.delete(f"/api/transactions/{tx_id}")
    assert missing.status_code == 404
