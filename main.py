"""FastAPI + SQLite backend for Budget Pocket API."""

from __future__ import annotations

import re
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEFAULT_DB_PATH = BASE_DIR / "data" / "budget.db"

TxType = Literal["income", "expense"]
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")

SEED_TRANSACTIONS: list[tuple[str, str, float, str, str]] = [
    ("income", "Allowance / Paycheck", 15000.00, "Monthly starter budget", "2026-03-01"),
    ("expense", "Groceries", 2450.00, "Weekly market run", "2026-03-02"),
    ("expense", "Learning", 499.00, "Python web course subscription", "2026-03-04"),
    ("expense", "Coffee & Snacks", 185.00, "Study cafe session", "2026-03-05"),
]


class TransactionIn(BaseModel):
    """Validated payload for creating or replacing a transaction."""

    tx_type: TxType
    category: str = Field(..., max_length=40)
    amount: float = Field(..., gt=0, le=1_000_000)
    note: str = Field(default="", max_length=200)
    tx_date: str

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category cannot be empty.")
        return cleaned

    @field_validator("note")
    @classmethod
    def clean_note(cls, value: str) -> str:
        return value.strip()

    @field_validator("tx_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        cleaned = value.strip()
        if not DATE_PATTERN.match(cleaned):
            raise ValueError("Date must use YYYY-MM-DD format.")
        datetime.strptime(cleaned, "%Y-%m-%d")
        return cleaned


class TransactionOut(BaseModel):
    """Serialized transaction record."""

    id: int
    tx_type: TxType
    category: str
    amount: float
    note: str
    tx_date: str
    created_at: str


class BudgetDB:
    """SQLite repository using parameterized SQL queries."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tx_type TEXT NOT NULL CHECK (tx_type IN ('income', 'expense')),
                        category TEXT NOT NULL,
                        amount REAL NOT NULL CHECK (amount > 0),
                        note TEXT NOT NULL DEFAULT '',
                        tx_date TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                existing = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
                if existing == 0:
                    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    conn.executemany(
                        """
                        INSERT INTO transactions (tx_type, category, amount, note, tx_date, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        [(t, c, a, n, d, now) for (t, c, a, n, d) in SEED_TRANSACTIONS],
                    )
                conn.commit()
            finally:
                conn.close()

    @staticmethod
    def _build_filters(
        tx_type: str | None, category: str | None, month: str | None
    ) -> tuple[str, list[Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if tx_type:
            clauses.append("tx_type = ?")
            params.append(tx_type)
        if category:
            clauses.append("LOWER(category) = LOWER(?)")
            params.append(category.strip())
        if month:
            clauses.append("substr(tx_date, 1, 7) = ?")
            params.append(month.strip())
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return where_sql, params

    def list_transactions(
        self,
        tx_type: TxType | None = None,
        category: str | None = None,
        month: str | None = None,
    ) -> list[dict[str, Any]]:
        where_sql, params = self._build_filters(tx_type, category, month)
        sql = f"""
            SELECT id, tx_type, category, ROUND(amount, 2) AS amount, note, tx_date, created_at
            FROM transactions
            {where_sql}
            ORDER BY tx_date DESC, id DESC
        """
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def get_summary(self, month: str | None = None) -> dict[str, Any]:
        where_sql, params = self._build_filters(None, None, month)
        totals_sql = f"""
            SELECT
                COALESCE(SUM(CASE WHEN tx_type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN tx_type = 'expense' THEN amount ELSE 0 END), 0) AS total_expenses
            FROM transactions
            {where_sql}
        """
        expense_where = f"{where_sql} {'AND' if where_sql else 'WHERE'} tx_type = 'expense'"
        cat_sql = f"""
            SELECT category, ROUND(SUM(amount), 2) AS total
            FROM transactions
            {expense_where}
            GROUP BY category
            ORDER BY total DESC
        """
        with self._lock:
            conn = self._connect()
            try:
                totals = conn.execute(totals_sql, params).fetchone()
                cat_rows = conn.execute(cat_sql, params).fetchall()
            finally:
                conn.close()

        total_income = round(float(totals["total_income"]), 2)
        total_expenses = round(float(totals["total_expenses"]), 2)
        net_balance = round(total_income - total_expenses, 2)

        breakdown = []
        for row in cat_rows:
            amount = float(row["total"])
            percent = round((amount / total_expenses) * 100, 1) if total_expenses > 0 else 0.0
            breakdown.append(
                {"category": row["category"], "total": amount, "percent": percent}
            )

        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net_balance": net_balance,
            "expense_by_category": breakdown,
        }

    def create_transaction(self, payload: TransactionIn) -> dict[str, Any]:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        amount = round(payload.amount, 2)
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    """
                    INSERT INTO transactions (tx_type, category, amount, note, tx_date, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (payload.tx_type, payload.category, amount, payload.note, payload.tx_date, now),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT id, tx_type, category, ROUND(amount, 2) AS amount, note, tx_date, created_at FROM transactions WHERE id = ?",
                    (cursor.lastrowid,),
                ).fetchone()
                return dict(row)
            finally:
                conn.close()

    def update_transaction(self, tx_id: int, payload: TransactionIn) -> dict[str, Any] | None:
        amount = round(payload.amount, 2)
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute(
                    """
                    UPDATE transactions
                    SET tx_type = ?, category = ?, amount = ?, note = ?, tx_date = ?
                    WHERE id = ?
                    """,
                    (payload.tx_type, payload.category, amount, payload.note, payload.tx_date, tx_id),
                )
                conn.commit()
                if cursor.rowcount == 0:
                    return None
                row = conn.execute(
                    "SELECT id, tx_type, category, ROUND(amount, 2) AS amount, note, tx_date, created_at FROM transactions WHERE id = ?",
                    (tx_id,),
                ).fetchone()
                return dict(row)
            finally:
                conn.close()

    def delete_transaction(self, tx_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cursor = conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
                conn.commit()
                return cursor.rowcount > 0
            finally:
                conn.close()


def create_app(db: BudgetDB | None = None) -> FastAPI:
    active_db = db or BudgetDB()

    app = FastAPI(
        title="Budget Pocket API",
        description="Beginner Foundation Level 3: FastAPI + SQLite + Aggregation Queries.",
        version="1.0.0",
    )

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_home() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/transactions")
    def list_transactions(
        tx_type: TxType | None = Query(default=None),
        category: str | None = Query(default=None),
        month: str | None = Query(default=None),
    ) -> dict[str, Any]:
        if month and not MONTH_PATTERN.match(month.strip()):
            raise HTTPException(status_code=422, detail="Month must use YYYY-MM format.")
        items = active_db.list_transactions(tx_type=tx_type, category=category, month=month)
        return {"transactions": items, "count": len(items)}

    @app.get("/api/summary")
    def get_summary(month: str | None = Query(default=None)) -> dict[str, Any]:
        if month and not MONTH_PATTERN.match(month.strip()):
            raise HTTPException(status_code=422, detail="Month must use YYYY-MM format.")
        return active_db.get_summary(month=month)

    @app.post(
        "/api/transactions",
        response_model=TransactionOut,
        status_code=status.HTTP_201_CREATED,
    )
    def create_transaction(payload: TransactionIn) -> dict[str, Any]:
        return active_db.create_transaction(payload)

    @app.put("/api/transactions/{tx_id}", response_model=TransactionOut)
    def update_transaction(tx_id: int, payload: TransactionIn) -> dict[str, Any]:
        updated = active_db.update_transaction(tx_id, payload)
        if updated is None:
            raise HTTPException(status_code=404, detail="Transaction not found")
        return updated

    @app.delete("/api/transactions/{tx_id}")
    def delete_transaction(tx_id: int) -> dict[str, Any]:
        if not active_db.delete_transaction(tx_id):
            raise HTTPException(status_code=404, detail="Transaction not found")
        return {"deleted": True, "id": tx_id}

    return app


app = create_app()
