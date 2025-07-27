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


